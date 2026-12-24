"""Protected directory provisioning for storage placeholders and local sync roots.

No mount operations or fstab writes. Only empty protected anchors may be
converted to explicitly enabled sync roots; never follow symlinks. The local checkout and administrator are trusted; the home owner can
rename entries in their home, so this is protection against accidental writes,
not a security boundary against a hostile local user.
"""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import pwd
import re
import socket
import stat
import subprocess
import sys


class AnchorError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise AnchorError(message)


def mount_table():
    result = []
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        left, right = line.split(' - ', 1)
        target = re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), left.split()[4])
        result.append((target, right.split()[0]))
    return result


def below(path, root):
    return path == root or path.startswith(root + '/')


def no_storage_mounts(root, read_mounts):
    for target, filesystem in read_mounts():
        require(not below(target, root), 'active mount in Storage; review before provisioning')
        require(filesystem != 'autofs' or not below(root, target),
                'automounted ancestry; review before provisioning')


def mount_id(fd):
    for line in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines():
        if line.startswith('mnt_id:'):
            return line.split()[1]
    raise AnchorError('cannot verify directory mount identity')


@contextmanager
def directory(name, parent=None):
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                 dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


@contextmanager
def account_home(home, uid):
    path = Path(home)
    require(path.is_absolute() and str(path) == home and home != '/' and '..' not in path.parts,
            'unsafe account home')
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for index, part in enumerate(path.parts[1:]):
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                            dir_fd=fd)
            os.close(fd)
            fd = child
            info = os.fstat(fd)
            final = index == len(path.parts) - 2
            require(info.st_uid == (uid if final else 0) and not info.st_mode & 0o022,
                    'unsafe account home ownership or writable ancestry')
            require(not final or not info.st_mode & stat.S_ISGID,
                    'setgid account home requires administrator review')
        yield fd
    finally:
        os.close(fd)


def inspect(parent, name, mode, owner, empty):
    """Return False only for an absent entry; refuse all ambiguous entries."""
    try:
        with directory(name, parent) as fd:
            info = os.fstat(fd)
            require(mount_id(fd) == mount_id(parent), 'unexpected mount at storage directory')
            require((info.st_uid, info.st_gid) == owner and stat.S_IMODE(info.st_mode) == mode,
                    f'{name}: existing directory has unexpected owner or mode; review manually')
            require(not empty or not os.listdir(fd), f'{name}: nonempty anchor; review manually')
    except FileNotFoundError:
        return False
    return True


def create(parent, name, mode, owner, empty):
    # Never chmod/chown an existing path. The process runs with a controlled
    # umask and verifies the newly created directory by descriptor.
    old_umask = os.umask(0)
    try:
        os.mkdir(name, mode=mode, dir_fd=parent)
    finally:
        os.umask(old_umask)
    require(inspect(parent, name, mode, owner, empty), 'new anchor disappeared')


def sync_state(parent, name, owner, sync_owner):
    """Inspect without repairing or traversing a mounted/symlinked path."""
    try:
        with directory(name, parent) as fd:
            info = os.fstat(fd)
            require(mount_id(fd) == mount_id(parent), 'unexpected mount at sync directory')
            mode = stat.S_IMODE(info.st_mode)
            identity = (info.st_uid, info.st_gid)
            if identity == owner and mode == 0o555:
                require(not os.listdir(fd), f'{name}: nonempty protected anchor; review manually')
                return 'protected'
            require(identity == sync_owner and mode & 0o700 == 0o700
                    and not mode & 0o7022,
                    f'{name}: existing sync directory has unexpected owner or mode; review manually')
            return 'ready'
    except FileNotFoundError:
        return 'missing'


def prepare_sync(parent, name, state, owner, sync_owner):
    """Create or convert only an empty protected directory, never its data."""
    require(sync_state(parent, name, owner, sync_owner) == state,
            'sync directory changed since preflight')
    if state == 'missing':
        # Create a protected anchor first, then convert the verified empty
        # directory by descriptor. A failure leaves a non-writable anchor.
        create(parent, name, 0o555, owner, True)
    with directory(name, parent) as fd:
        info = os.fstat(fd)
        require(mount_id(fd) == mount_id(parent)
                and (info.st_uid, info.st_gid) == owner
                and stat.S_IMODE(info.st_mode) == 0o555
                and not os.listdir(fd), 'sync anchor changed; refusing conversion')
        # Make it private while still root-owned, then transfer ownership.
        # Never recursively modify metadata or touch existing sync data.
        os.fchmod(fd, 0o700)
        if owner != sync_owner:
            os.fchown(fd, *sync_owner)
        require((os.fstat(fd).st_uid, os.fstat(fd).st_gid) == sync_owner,
                'sync ownership verification failed')
    require(sync_state(parent, name, owner, sync_owner) == 'ready',
            'sync directory verification failed')


def provision(home_fd, home, names, check=False, read_mounts=mount_table, owner=(0, 0),
              sync_names=(), sync_owner=None, mounted_names=()):
    """Provision protected placeholders and explicitly enabled local sync roots.

    The caller supplies validated names and has already checked persistent
    configuration. Check mode performs the same read-only preflight. No
    sync client configuration, migration or monitor operation occurs here.
    """
    require(all(isinstance(n, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', n)
                for n in names) and len(names) == len(set(names)), 'unsafe storage names')
    sync_names = set(sync_names)
    mounted_names = set(mounted_names)
    require(mounted_names <= set(names) - sync_names, 'invalid mounted anchor selection')
    # Caller must verify exact active source and unit ownership before
    # supplying mounted_names. Never open an active target.
    original_mounts = read_mounts
    def read_mounts():
        return [(target, fs) for target, fs in original_mounts()
                if target not in {home + '/Storage/' + name for name in mounted_names}]
    require(sync_names <= set(names) and (not sync_names or sync_owner is not None),
            'invalid sync directory selection')
    root = home + '/Storage'
    no_storage_mounts(root, read_mounts)
    exists = inspect(home_fd, 'Storage', 0o755, owner, False)
    require(exists or not mounted_names, 'mounted target without protected Storage root')
    pending = {name: 'missing' for name in names}
    if exists:
        with directory('Storage', home_fd) as fd:
            require(mount_id(fd) == mount_id(home_fd), 'unexpected Storage mount')
            for name in names:
                if name in mounted_names:
                    pending[name] = 'ready'
                elif name in sync_names:
                    pending[name] = sync_state(fd, name, owner, sync_owner)
                else:
                    pending[name] = 'ready' if inspect(fd, name, 0o555, owner, True) else 'missing'
    changed = not exists or any(state != 'ready' for state in pending.values())
    if check or not changed:
        return changed
    no_storage_mounts(root, read_mounts)
    if not exists:
        create(home_fd, 'Storage', 0o755, owner, False)
    with directory('Storage', home_fd) as fd:
        require(mount_id(fd) == mount_id(home_fd), 'unexpected Storage mount')
        for name, state in pending.items():
            if state == 'ready':
                continue
            no_storage_mounts(root, read_mounts)
            if name in sync_names:
                prepare_sync(fd, name, state, owner, sync_owner)
            else:
                create(fd, name, 0o555, owner, True)
    return changed


def check_units(home, names):
    from fstab import unit_name

    for target in [home + '/Storage'] + [home + '/Storage/' + n for n in names]:
        for suffix in ('mount', 'automount'):
            unit = unit_name(target, suffix)
            result = subprocess.run(['/usr/bin/systemctl', 'show', '--property=LoadState',
                                     '--value', unit], capture_output=True, text=True, timeout=10)
            require(result.stdout.strip() == 'not-found',
                    'existing or unverifiable systemd storage unit; review before provisioning')


def main():
    from fstab import parse
    from manifest import HOSTS, ManifestError, load, validate

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--host', required=True, choices=HOSTS)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        require(os.geteuid() == 0 and socket.gethostname().split('.')[0] == args.host,
                'run as root on the selected personal host')
        account = pwd.getpwnam('jonas')
        require(account.pw_uid > 0 and account.pw_gid > 0, 'invalid personal account')
        effective = validate(load(args.manifest))[args.host]
        require(all(backend is None or backend['kind'] == 'sync' for backend in effective.values()),
                'enabled mount backend requires the completed provisioning and migration workflow')
        sync_names = [name for name, backend in effective.items() if backend and backend['kind'] == 'sync']
        root = account.pw_dir + '/Storage'
        no_storage_mounts(root, mount_table)
        _, records = parse(Path('/etc/fstab').read_text())
        require(not any(record.owner is not None or below(record.entry.target, root)
                        for record in records), 'existing storage fstab entry; review before provisioning')
        check_units(account.pw_dir, list(effective))
        with account_home(account.pw_dir, account.pw_uid) as fd:
            changed = provision(fd, account.pw_dir, list(effective), check=args.check,
                                sync_names=sync_names, sync_owner=(account.pw_uid, account.pw_gid))
        print(json.dumps({'changed': changed}))
    except (AnchorError, ManifestError, OSError, KeyError, subprocess.SubprocessError) as error:
        # Avoid exposing mount sources or secret identity values in logs.
        print(str(error) if isinstance(error, (AnchorError, ManifestError))
              else 'storage preflight failed; inspect local paths and systemd state', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
