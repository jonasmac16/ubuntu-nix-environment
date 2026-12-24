"""Local privileged convergence for reviewed storage registrations.

Run only through the trusted local Ansible checkout. Never format devices,
move existing mounts, rotate credentials, or remove active entries.
"""

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import pwd
import socket
import stat
import subprocess
import sys
import tempfile

from activation import ActivationError, Systemd, actions, generated
from anchors import AnchorError, account_home, provision, mount_table
from credential_store import inspect_bundle, publish_bundle
from enroll import alias_matches, discover, flatten, select
from fstab import candidate, parse, source_key, unit_name
from manifest import BLOCK, NETWORK, HOSTS, ManifestError, fields, load, require, unique_object, validate
from network_transaction import ApplyError, converge
from preflight import prepare
from status import classify, read_mounts
from transaction import TransactionError, snapshot, sync_directory, trusted_directory

ROOT = Path('/etc/unified-storage')
FSTAB = Path('/etc/fstab')
PACKAGES = {'nfs': 'nfs-common', 'smb': 'cifs-utils', 'sshfs': 'sshfs',
            'ext4': 'e2fsprogs', 'exfat': 'exfatprogs', 'ntfs': 'ntfs-3g'}


def packages(effective):
    return sorted({PACKAGES[b['kind'] if b['kind'] in NETWORK else b['filesystem']]
                   for b in effective.values() if b and b['kind'] != 'sync'
                   and (b['kind'] in NETWORK or b['filesystem'] in PACKAGES)})


@contextmanager
def locked(check=False):
    # Lock the trusted existing directory, without creating a lock file
    # in check mode. All feature operations use this same lock.
    fd = os.open('/run/lock', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        require(os.fstat(fd).st_uid == 0, 'untrusted lock directory')
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def ensure_dir(path, mode, check):
    try:
        info = path.lstat()
    except FileNotFoundError:
        if not check:
            path.mkdir(mode=mode)
            os.chmod(path, mode)
            ensure_dir(path, mode, True)
        return True
    require(stat.S_ISDIR(info.st_mode) and (info.st_uid, info.st_gid) == (0, 0)
            and stat.S_IMODE(info.st_mode) == mode, 'unsafe storage state directory')
    return False


def metadata_state(path, content, check):
    try:
        old = snapshot(path)
    except FileNotFoundError:
        old = None
    if old:
        require(old.mode == 0o644 and old.gid == 0, 'unsafe runtime metadata')
        if old.content == content:
            return False
    if check:
        return True
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.identity-', delete=False) as f:
        staged = Path(f.name)
        try:
            f.write(content)
            f.flush()
            os.fchmod(f.fileno(), 0o644)
            os.fsync(f.fileno())
            try:
                current = snapshot(path)
            except FileNotFoundError:
                current = None
            require(current == old, 'runtime metadata changed during provisioning')
            os.replace(staged, path)
            sync_directory(path.parent)
        finally:
            staged.unlink(missing_ok=True)
    return True


def verify_candidate(path, missing=()):
    """Distro parse + verification; exclude only known absent optional UUIDs.

    The full candidate is parsed by findmnt first. For absent optional
    devices verify all remaining entries independently; omitted entries
    must be exact rendered UUID entries with nofail and protected anchors.
    No blanket suppression of findmnt errors.
    """
    def run(args):
        result = subprocess.run(['/usr/bin/findmnt', *args], capture_output=True,
                                text=True, timeout=20)
        require(result.returncode == 0, 'distro fstab validation failed; inspect locally')
        return result.stdout
    _, records = parse(Path(path).read_text())
    if not records:
        return
    parsed = json.loads(run(['--fstab', '--tab-file', str(path), '--json',
                             '--list', '--output', 'SOURCE,TARGET,FSTYPE,OPTIONS']))['filesystems']
    require(len(parsed) == len(records), 'fstab parser disagreement')
    for row, record in zip(parsed, records):
        require(row['target'] == record.entry.target and row['fstype'] == record.entry.filesystem
                and row['source'] == record.entry.source and row['options'] == record.entry.options,
                'fstab parser disagreement')
    if not missing:
        run(['--verify', '--tab-file', str(path)])
        return
    lines, records = parse(Path(path).read_text())
    skip = set()
    for record in records:
        if record.owner in missing:
            require(record.entry.source.startswith('UUID=') and
                    'nofail' in record.entry.options.split(','), 'invalid optional device exception')
            skip.update((record.line - 1, record.line))
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8') as filtered:
        filtered.write(''.join(line for i, line in enumerate(lines) if i not in skip))
        filtered.flush()
        if len(records) > len(skip) // 2:
            run(['--verify', '--tab-file', filtered.name])


def inspect_state(home, effective, entries, text, systemd, mounts, tree):
    """Return candidate, active names and absent block names; no path access."""
    devices, _ = flatten(tree)
    values = list(devices.values())
    def resolve(source):
        matches = alias_matches(source, devices)
        return devices[matches[0]].get('uuid') if len(matches) == 1 else None
    root = home + '/Storage'
    _, records = parse(text)
    owned = {r.owner: r.entry for r in records if r.owner}
    # Routine convergence cannot remove or change an existing registration.
    # Use the separate reviewed cleanup/migration procedure instead.
    require(all(name in entries and entries[name] == entry for name, entry in owned.items()),
            'existing managed entry differs; reviewed migration or cleanup required')
    active, absent = set(), set()
    for name, backend in effective.items():
        target = root + '/' + name
        exact = [m for m in mounts if m.target == target]
        state, _ = classify(root, name, backend, mounts, values)
        if exact:
            require(name in owned and state in ('automount armed', 'mounted expected source'),
                    'foreign or unverifiable active storage mount')
            active.add(name)
        else:
            require(state not in ('wrong source', 'wrong source or overlapping mount'),
                    'overlapping storage mount')
        if name in entries and backend['kind'] in BLOCK:
            require(backend['filesystem'] != 'btrfs', 'Btrfs topology requires separate verification')
            matches = [d for d in values if isinstance(d.get('uuid'), str)
                       and d['uuid'].lower() == backend['source'].lower()]
            require(len(matches) <= 1, 'duplicate filesystem UUID')
            if not matches:
                absent.add(name)
            else:
                # Reuse enrollment's system-disk and topology checks,
                # including foreign fstab and live mount conflicts.
                select(tree, [m for m in mounts if not (m.target == target and
                       m.filesystem == 'autofs' and name in owned)], text, matches[0]['name'], home, name)
        if name in entries and backend['kind'] in NETWORK:
            for mount in mounts:
                if mount.target == target or mount.filesystem == 'autofs':
                    continue
                types = {'nfs': ('nfs', 'nfs4'), 'smb': ('cifs', 'smb3'),
                         'sshfs': ('fuse.sshfs',)}
                if mount.filesystem in types[backend['kind']]:
                    from fstab import Entry
                    try:
                        key = source_key(Entry(mount.source, mount.target, mount.filesystem, ''), resolve)
                    except ValueError:
                        continue
                    require(key != source_key(entries[name], resolve),
                            'network source already mounted elsewhere')
        for suffix in ('mount', 'automount'):
            unit = unit_name(target, suffix)
            info = systemd.show(unit)
            if info.get('LoadState') == 'not-found':
                require(name not in active or (suffix == 'automount' and
                        backend['mountPolicy'] == 'always'), 'active target has no reviewed generated unit')
                continue
            require(name in owned and (suffix == 'mount' or
                    'x-systemd.automount' in owned[name].options.split(',')),
                    'foreign systemd storage unit')
            generated(info, unit, owned[name], automount=suffix == 'automount')
    require(not any(m.target == root or (m.target.startswith(root + '/') and
                m.target not in {root + '/' + n for n in active}) for m in mounts),
            'unexpected nested or foreign storage mount')
    for suffix in ('mount', 'automount'):
        require(systemd.show(unit_name(root, suffix)).get('LoadState') == 'not-found',
                'foreign Storage root unit')
    result = candidate(text, home, entries, [m.target for m in mounts], resolve)
    # findmnt verification may stat targets: never validate a changed
    # candidate while any feature automount is armed.
    require(result == text or not active, 'stop existing storage units before changing fstab')
    return result, active, absent


def reviewed_migration(home, name, entries, text, systemd, mounts, tree):
    """Local inactive-only migration/adoption, bound to the preview digest."""
    from migration import preview
    require(name in entries, 'migration requires a registered mount backend')
    devices, _ = flatten(tree)
    def resolve(source):
        found = alias_matches(source, devices)
        return devices[found[0]].get('uuid') if len(found) == 1 else None
    result = preview(text, home, name, entries[name], [m.target for m in mounts], resolve)
    require(not result.active, 'stop consumers and old mount/automount before migration')
    # Existing old units must be inactive and generated from fstab, not
    # a native unit or override. No implicit unmount or service shutdown.
    for suffix in ('mount', 'automount'):
        unit = unit_name(result.old_target, suffix)
        info = systemd.show(unit)
        if info.get('LoadState') != 'not-found':
            require(info.get('LoadState') == 'loaded' and info.get('SourcePath') == '/etc/fstab'
                    and info.get('FragmentPath') in tuple(str(Path('/run/systemd') / d / unit)
                        for d in ('generator', 'generator.early', 'generator.late'))
                    and not info.get('DropInPaths') and info.get('Where') == result.old_target
                    and info.get('ActiveState') in ('inactive', 'failed'),
                    'old unit is active or foreign; review manually')
    # Exact adopted line must remain convergent. Aliases/options that
    # differ from the declared candidate need explicit reconciliation.
    _, records = parse(result.text)
    require(next(r.entry for r in records if r.owner == name) == entries[name],
            'adopted entry differs from declared canonical source/options; reconcile locally')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--host', required=True, choices=HOSTS)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--migration')
    parser.add_argument('--approval')
    args = parser.parse_args()
    try:
        require(os.geteuid() == 0 and socket.gethostname().split('.')[0] == args.host,
                'wrong local host or privilege')
        account = pwd.getpwnam('jonas')
        home, uid, gid = account.pw_dir, account.pw_uid, account.pw_gid
        require(uid > 0 and gid > 0, 'invalid personal account')
        data = json.load(sys.stdin, object_pairs_hook=unique_object)
        fields(data, {'identities', 'credentials'}, set(), 'runtime input')
        manifest = load(args.manifest)
        effective = validate(manifest, data['identities'])[args.host]
        entries, bundles, metadata = prepare(manifest, args.host, home, uid, gid,
                                             data['identities'], data['credentials'])
        sync_names = [n for n, b in effective.items() if b and b['kind'] == 'sync']
        with locked(args.check):
            systemd = Systemd()
            expected = snapshot(FSTAB)
            text = expected.content.decode()
            initial_mounts = read_mounts()
            initial_tree = discover() if any(b and b['kind'] in BLOCK for b in effective.values()) else {'blockdevices': []}
            require(not args.approval or args.migration, 'approval requires a migration name')
            planned_text = text
            if args.migration:
                migration = reviewed_migration(home, args.migration, entries, text, systemd,
                                               initial_mounts, initial_tree)
                if not args.check:
                    require(args.approval == migration.approval, 'migration approval missing or stale')
                planned_text = migration.text
            result, active, absent = inspect_state(home, effective, entries, planned_text, systemd,
                                                   initial_mounts, initial_tree)
            require(result == text or not active, 'stop all existing storage units before fstab changes')
            anchors_ready = False
            def revalidate():
                current_mounts = read_mounts()
                # Compare relevant mount table entries without probing targets.
                def relevant(mounts):
                    return [m for m in mounts if m.target == home or m.target.startswith(home + '/Storage')]
                require(relevant(current_mounts) == relevant(initial_mounts),
                        'storage mount state changed; repeat review')
                if any(b and b['kind'] in BLOCK for b in effective.values()):
                    require(discover() == initial_tree, 'device state changed; repeat review')
                require(load(args.manifest) == manifest, 'manifest changed; repeat review')
                if anchors_ready:
                    with account_home(home, uid) as current_fd:
                        require(not provision(current_fd, home, list(effective), check=True,
                                              sync_names=sync_names, sync_owner=(uid, gid),
                                              mounted_names=active), 'protected anchor changed; repeat review')
                if args.migration:
                    require(current_mounts == initial_mounts, 'migration mount state changed; repeat preview')
                    require(reviewed_migration(home, args.migration, entries, text, systemd,
                                               current_mounts, initial_tree).approval == migration.approval,
                            'migration approval changed')
            with account_home(home, uid) as fd:
                anchor_change = provision(fd, home, list(effective), check=True,
                                          sync_names=sync_names, sync_owner=(uid, gid),
                                          mounted_names=active)
                # Disabled defaults retain existing no-op behavior and
                # create no credential or runtime state directories.
                if not entries:
                    require(not bundles and result == text, 'unexpected disabled mount state')
                    if not args.check:
                        revalidate()
                        provision(fd, home, list(effective), sync_names=sync_names,
                                  sync_owner=(uid, gid))
                    print(json.dumps({'changed': anchor_change}))
                    return 0
                root_missing = ensure_dir(ROOT, 0o755, True)
                cred_root = ROOT / 'credentials'
                backups = ROOT / 'backups'
                creds_missing = root_missing or ensure_dir(cred_root, 0o700, True)
                backup_missing = root_missing or ensure_dir(backups, 0o700, True)
                credential_change = any([inspect_bundle(cred_root, n, files)
                                         for n, files in bundles.items()]) if not creds_missing else bool(bundles)
                meta_bytes = (json.dumps(metadata, sort_keys=True) + '\n').encode()
                meta_change = root_missing or metadata_state(ROOT / 'identities.json', meta_bytes, True)
                plan = actions(home, entries, effective)
                needs_activation = any(a.name not in active and
                                       (a.automount or a.name not in absent) for a in plan)
                changed = (anchor_change or root_missing or creds_missing or backup_missing
                           or credential_change or meta_change or result != text or needs_activation)
                if args.check:
                    # No writes or automount access. Full distro validation
                    # follows creation of protected anchors in real apply.
                    output = {'changed': bool(changed)}
                    if args.migration:
                        output['migration'] = {'name': migration.name, 'operation': migration.operation,
                                               'oldTarget': migration.old_target, 'newTarget': migration.new_target,
                                               'approval': migration.approval}
                    print(json.dumps(output))
                    return 0
                revalidate()
                require(snapshot(FSTAB) == expected, 'fstab changed; repeat review')
                provision(fd, home, list(effective), sync_names=sync_names,
                          sync_owner=(uid, gid), mounted_names=active)
                anchors_ready = True
                revalidate()
                ensure_dir(ROOT, 0o755, False)
                ensure_dir(cred_root, 0o700, False)
                ensure_dir(backups, 0o700, False)
                for name, files in bundles.items():
                    publish_bundle(cred_root, name, files)
                # Publish identity only after successful activation. On
                # failure, leave old metadata and private staged bundles
                # for reviewed recovery; never remove possibly used keys.
                if result != text:
                    require(not os.listxattr(FSTAB), 'fstab extended metadata requires manual review')
                converge(home, plan, FSTAB, expected, result.encode(), backups,
                         lambda path: verify_candidate(path, absent), revalidate,
                         systemd, read_mounts)
                metadata_state(ROOT / 'identities.json', meta_bytes, False)
                print(json.dumps({'changed': bool(changed)}))
                return 0
    except (ManifestError, AnchorError, ActivationError, ApplyError, TransactionError) as error:
        # These domain exceptions are intentionally redacted. Never print
        # arbitrary subprocess, parser or OS exceptions containing inputs.
        print(f'storage provisioning refused: {error}', file=sys.stderr)
        return 1
    except Exception:
        print('storage provisioning refused or incomplete; inspect local state and private backups; see docs/storage.md',
              file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
