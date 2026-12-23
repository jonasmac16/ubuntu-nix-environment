"""Protected directory provisioning for the disabled storage namespace.

No mount operations or fstab writes. Never repair existing metadata or follow
symlinks. The local checkout and administrator are trusted; the home owner can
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


def provision(home_fd, home, names, check=False, read_mounts=mount_table, owner=(0, 0)):
    """Create only missing root-owned placeholders; return whether changed.

    The caller supplies validated names and has already checked persistent
    configuration. Check mode performs the same read-only preflight.
    """
    require(all(isinstance(n, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', n)
                for n in names) and len(names) == len(set(names)), 'unsafe storage names')
    root = home + '/Storage'
    no_storage_mounts(root, read_mounts)
    exists = inspect(home_fd, 'Storage', 0o755, owner, False)
    missing = list(names)
    if exists:
        with directory('Storage', home_fd) as fd:
            require(mount_id(fd) == mount_id(home_fd), 'unexpected Storage mount')
            missing = [n for n in names if not inspect(fd, n, 0o555, owner, True)]
    changed = not exists or bool(missing)
    if check or not changed:
        return changed
    no_storage_mounts(root, read_mounts)
    if not exists:
        create(home_fd, 'Storage', 0o755, owner, False)
    with directory('Storage', home_fd) as fd:
        require(mount_id(fd) == mount_id(home_fd), 'unexpected Storage mount')
        for name in missing:
            no_storage_mounts(root, read_mounts)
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
        require(all(backend is None for backend in effective.values()),
                'enabled storage backend requires the completed provisioning and migration workflow')
        root = account.pw_dir + '/Storage'
        no_storage_mounts(root, mount_table)
        _, records = parse(Path('/etc/fstab').read_text())
        require(not any(record.owner is not None or below(record.entry.target, root)
                        for record in records), 'existing storage fstab entry; review before provisioning')
        check_units(account.pw_dir, list(effective))
        with account_home(account.pw_dir, account.pw_uid) as fd:
            changed = provision(fd, account.pw_dir, list(effective), check=args.check)
        print(json.dumps({'changed': changed}))
    except (AnchorError, ManifestError, OSError, KeyError, subprocess.SubprocessError) as error:
        # Avoid exposing mount sources or secret identity values in logs.
        print(str(error) if isinstance(error, (AnchorError, ManifestError))
              else 'storage preflight failed; inspect local paths and systemd state', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
