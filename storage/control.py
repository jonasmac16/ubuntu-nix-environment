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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('eject', 'remount'))
    parser.add_argument('name')
    parser.add_argument('--yes', action='store_true', help='confirm the selected local operation')
    args = parser.parse_args()
    try:
        host = socket.gethostname().split('.')[0]
        require(os.geteuid() == 0 and host in HOSTS, 'run as root on the selected personal host')
        account = pwd.getpwnam('jonas')
        manifest = load(Path(__file__).resolve().with_name('locations.json'))
        effective = read(manifest, host)
        require(args.name in effective, 'unknown storage location')
        with locked():
            before = snapshot('/etc/fstab')
            action = reviewed_action(account.pw_dir, args.name, effective[args.name],
                                     before.content.decode(), account.pw_uid, account.pw_gid)
            require(args.yes or (sys.stdin.isatty() and
                    input(f'Type yes to {args.operation} {args.name}: ') == 'yes'),
                    'operation not confirmed')
            require(snapshot('/etc/fstab') == before, 'fstab changed; repeat review')
            systemd = Systemd()
            if args.operation == 'eject':
                eject(account.pw_dir, action, systemd)
                print('Mount and trigger inactive. For portable drives, verify no other partition is mounted before disconnecting.')
            else:
                activate(account.pw_dir, [action], systemd)
                print('Reviewed unit start attempted; inspect storage status. On-demand mounts arm without accessing the share.')
        return 0
    except Exception:
        print('Storage operation refused or incomplete; inspect local mount/unit state. Do not force removal.',
              file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
