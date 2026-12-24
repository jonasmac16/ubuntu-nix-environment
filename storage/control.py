"""Explicit local mount lifecycle commands. No force, lazy unmount or poweroff."""

import argparse
import os
from pathlib import Path
import pwd
import socket
import sys

from activation import Systemd, actions, activate, generated
from fstab import parse, render
from manifest import BLOCK, HOSTS, NETWORK, load, require
from provision import locked
from runtime_identity import read
from status import classify, read_devices, read_mounts
from transaction import snapshot


def reviewed_action(home, name, backend, fstab, uid, gid):
    require(backend is not None and backend['kind'] in BLOCK | NETWORK
            and 'source' in backend, 'location has no verified mount registration')
    entry = render(home, name, backend, uid, gid)
    _, records = parse(fstab)
    owned = [r for r in records if r.owner == name]
    require(len(owned) == 1 and owned[0].entry == entry,
            'fstab does not match the reviewed registration')
    require(sum(r.entry.target == entry.target for r in records) == 1,
            'duplicate fstab target')
    return actions(home, {name: entry}, {name: backend})[0]


def eject(home, action, systemd, mounts=read_mounts, devices=read_devices):
    """Stop the trigger, then the expected mount normally; never rearm here."""
    def state():
        return classify(home + '/Storage', action.name, action.backend, mounts(),
                        devices() if action.backend['kind'] in BLOCK else [])[0]
    def verify():
        require(state() in ('absent', 'automount armed', 'mounted expected source'),
                'unexpected source; refusing eject')
    generated(systemd.show(action.mount), action.mount, action.entry)
    if action.automount:
        generated(systemd.show(action.automount), action.automount, action.entry, automount=True)
    verify()
    if action.automount and systemd.show(action.automount).get('ActiveState') != 'inactive':
        systemd.stop(action.automount)
        require(systemd.show(action.automount).get('ActiveState') == 'inactive',
                'automount still active')
    verify()
    if state() == 'mounted expected source':
        systemd.stop(action.mount)
    require(state() == 'absent' and systemd.show(action.mount).get('ActiveState') in ('inactive', 'failed'),
            'mount still active; close consumers and retry, never force')
    return True


def cleanup(home, name, manifest, host, systemd, before):
    """Remove only an inactive owned entry after explicit unenrollment."""
    from anchors import account_home, inspect, directory, no_storage_mounts, mount_table
    from enroll import alias_matches, discover, flatten
    from fstab import candidate, unit_name
    from manifest import validate
    from provision import ROOT, ensure_dir, verify_candidate
    from transaction import publish
    effective = validate(manifest)[host]
    require(name in effective and effective[name] is None, 'disable the registration before cleanup')
    _, records = parse(before.content.decode())
    owned = {r.owner: r.entry for r in records if r.owner}
    require(name in owned and owned[name].target == home + '/Storage/' + name,
            'no matching owned entry')
    no_storage_mounts(home + '/Storage', mount_table)
    account = pwd.getpwnam('jonas')
    with account_home(home, account.pw_uid) as fd:
        require(inspect(fd, 'Storage', 0o755, (0, 0), False), 'missing protected Storage root')
        with directory('Storage', fd) as root:
            require(inspect(root, name, 0o555, (0, 0), True), 'unsafe cleanup anchor')
    for suffix in ('mount', 'automount'):
        unit = unit_name(owned[name].target, suffix)
        info = systemd.show(unit)
        if info.get('LoadState') != 'not-found':
            generated(info, unit, owned[name], automount=suffix == 'automount')
            require(info.get('ActiveState') in ('inactive', 'failed'), 'unit still active')
    devices, _ = flatten(discover())
    def resolve(source):
        found = alias_matches(source, devices)
        return devices[found[0]].get('uuid') if len(found) == 1 else None
    del owned[name]
    result = candidate(before.content.decode(), home, owned, [], resolve)
    ensure_dir(ROOT, 0o755, False)
    backups = ROOT / 'backups'
    ensure_dir(backups, 0o700, False)
    def verify(path):
        no_storage_mounts(home + '/Storage', mount_table)
        verify_candidate(path)
    require(not os.listxattr('/etc/fstab'), 'fstab extended metadata requires review')
    published, _ = publish('/etc/fstab', before, result.encode(), backups, verify)
    try:
        systemd.reload()
        for suffix in ('mount', 'automount'):
            require(systemd.show(unit_name(home + '/Storage/' + name, suffix)).get('LoadState') == 'not-found',
                    'old unit still loaded')
    except Exception:
        no_storage_mounts(home + '/Storage', mount_table)
        publish('/etc/fstab', published, before.content, backups, verify)
        systemd.reload()
        raise
    # Retain anchors, private credentials and runtime metadata for
    # explicit reviewed cleanup. Never delete a possibly referenced key.
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('eject', 'remount', 'cleanup'))
    parser.add_argument('name')
    parser.add_argument('--yes', action='store_true', help='confirm the selected local operation')
    args = parser.parse_args()
    try:
        host = socket.gethostname().split('.')[0]
        require(os.geteuid() == 0 and host in HOSTS, 'run as root on the selected personal host')
        account = pwd.getpwnam('jonas')
        manifest = load(Path(__file__).resolve().with_name('locations.json'))
        if args.operation != 'cleanup':
            effective = read(manifest, host)
            require(args.name in effective, 'unknown storage location')
        with locked():
            before = snapshot('/etc/fstab')
            if args.operation != 'cleanup':
                action = reviewed_action(account.pw_dir, args.name, effective[args.name],
                                         before.content.decode(), account.pw_uid, account.pw_gid)
            require(args.yes or (sys.stdin.isatty() and
                    input(f'Type yes to {args.operation} {args.name}: ') == 'yes'),
                    'operation not confirmed')
            require(snapshot('/etc/fstab') == before, 'fstab changed; repeat review')
            systemd = Systemd()
            if args.operation == 'cleanup':
                cleanup(account.pw_dir, args.name, manifest, host, systemd, before)
                print('Owned inactive fstab entry removed. Review retained credentials and reapply reviewed configuration.')
            elif args.operation == 'eject':
                eject(account.pw_dir, action, systemd)
                print('Mount and trigger inactive. For portable drives, verify no other partition is mounted before disconnecting.')
            else:
                from anchors import account_home, directory, inspect, mount_table, no_storage_mounts
                state, _ = classify(account.pw_dir + '/Storage', action.name, action.backend,
                                    read_mounts(), read_devices() if action.backend['kind'] in BLOCK else [])
                require(state in ('absent', 'automount armed', 'mounted expected source'),
                        'unexpected mount identity')
                if state == 'absent':
                    target = account.pw_dir + '/Storage/' + action.name
                    require(not any(t == target or t.startswith(target + '/') or
                                    (fs == 'autofs' and target.startswith(t + '/'))
                                    for t, fs in mount_table()), 'unsafe remount ancestry')
                    with account_home(account.pw_dir, account.pw_uid) as fd:
                        require(inspect(fd, 'Storage', 0o755, (0, 0), False), 'missing protected root')
                        with directory('Storage', fd) as root:
                            require(inspect(root, action.name, 0o555, (0, 0), True), 'unsafe remount anchor')
                activate(account.pw_dir, [action], systemd)
                print('Reviewed unit start attempted; inspect storage status. On-demand mounts arm without accessing the share.')
        return 0
    except Exception:
        print('Storage operation refused or incomplete; inspect local mount/unit state. Do not force removal.',
              file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
