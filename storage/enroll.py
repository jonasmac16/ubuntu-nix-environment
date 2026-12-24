"""Read-only device discovery and encrypted/public registration planning.

No device writes, mount operations or automatic deployment. The manifest is the only registration inventory.
"""

import argparse
import copy
import fcntl
import json
import os
from pathlib import Path
import pwd
import socket
import subprocess
import sys
import tempfile

from fstab import parse, target_for
from manifest import HOSTS, BLOCK, ManifestError, UUID_PATTERNS, load, require, validate
from status import read_mounts
from transaction import snapshot, sync_directory, trusted_directory, TransactionError


def flatten(tree):
    devices = {}
    edges = set()

    def visit(node, parent=None):
        key = node['maj:min']
        require(isinstance(key, str) and ':' in key, 'invalid block device metadata')
        data = {k: v for k, v in node.items() if k != 'children'}
        require(key not in devices or devices[key] == data, 'ambiguous block device metadata')
        devices[key] = data
        if parent is not None:
            edges.add((parent, key))
        for child in node.get('children', []):
            visit(child, key)

    for node in tree['blockdevices']:
        visit(node)
    return devices, edges


def connected(key, edges):
    """Conservatively exclude the entire disk and any mapper/RAID chain."""
    group = {key}
    while True:
        expanded = group | {b for a, b in edges if a in group} | {a for a, b in edges if b in group}
        if expanded == group:
            return group
        group = expanded


def system_target(target, home):
    if target in ('/', 'none', 'swap', home):
        return True
    return any(target == p or target.startswith(p + '/') for p in (
        '/boot', '/usr', '/var', '/etc', '/opt', '/srv', '/root', '/home',
        '/run', '/tmp', '/sys', '/proc', '/dev'
    )) and not target.startswith(home + '/Storage/')


def alias_matches(source, devices):
    for prefix, field in (('UUID=', 'uuid'), ('LABEL=', 'label'),
                          ('PARTUUID=', 'partuuid'), ('PARTLABEL=', 'partlabel')):
        if source.startswith(prefix):
            value = source[len(prefix):]
            return [k for k, d in devices.items() if isinstance(d.get(field), str)
                    and (d[field].lower() == value.lower() if field in ('uuid', 'partuuid')
                         else d[field] == value)]
    if source.startswith('/dev/'):
        real = os.path.realpath(source)
        return [k for k, d in devices.items() if d.get('name') == real]
    return []


def select(tree, mounts, fstab, device, home, name):
    devices, edges = flatten(tree)
    matches = [k for k, d in devices.items() if d.get('name') == device]
    require(len(matches) == 1, 'select exactly one existing partition')
    key = matches[0]
    d = devices[key]
    filesystem = d.get('fstype')
    require(d.get('type') == 'part' and filesystem in UUID_PATTERNS,
            'only supported existing filesystem partitions may be enrolled')
    require(filesystem != 'btrfs', 'Btrfs device/subvolume topology requires separate verification')
    require(not d.get('ro'), 'read-only device requires administrator review')
    uuid = d.get('uuid')
    require(isinstance(uuid, str) and uuid and
            len(alias_matches('UUID=' + uuid, devices)) == 1, 'missing or duplicate filesystem UUID')
    parents = [a for a, b in edges if b == key]
    require(len(parents) == 1 and devices[parents[0]].get('type') == 'disk'
            and not any(a == key for a, _ in edges), 'ambiguous device ancestry')
    group = connected(key, edges)
    require(not any(devices[k].get('fstype') == 'swap' for k in group),
            'system or swap backing disk is not eligible')
    for k in group:
        for target in devices[k].get('mountpoints') or []:
            if target:
                require(not system_target(target, home) and target != '[SWAP]',
                        'system backing disk is not eligible')
    require(not any(m.device in group and system_target(m.target, home) for m in mounts),
            'system backing disk is not eligible')
    _, records = parse(fstab)
    persistent = []
    target = target_for(home, name)
    for record in records:
        entry = record.entry
        aliases = alias_matches(entry.source, devices)
        if system_target(entry.target, home) and entry.filesystem != 'tmpfs':
            if entry.source.startswith(('UUID=', 'LABEL=', 'PARTUUID=', 'PARTLABEL=', '/dev/')):
                require(len(aliases) == 1, 'unresolved system fstab identity; review locally')
            require(not group.intersection(aliases), 'system fstab backing disk is not eligible')
        if key in aliases:
            require(len(aliases) == 1, 'ambiguous fstab device alias')
            persistent.append(record)
        elif entry.target == target or entry.target.startswith(target + '/'):
            require(False, 'foreign fstab target; review locally')
    require(len(persistent) <= 1, 'duplicate persistent device entries')
    active = [m for m in mounts if m.device == key]
    require(len(active) <= 1 and all(m.root == '/' for m in active),
            'ambiguous or bind-mounted device')
    require(not any(m.device != key and (m.target == target or m.target.startswith(target + '/'))
                    for m in mounts), 'foreign active mount at requested target')
    conflict = 'none'
    if persistent:
        record = persistent[0]
        entry = record.entry
        require(entry.filesystem in (filesystem, 'ntfs3' if filesystem == 'ntfs' else filesystem)
                and not {'bind', 'rbind', 'loop'}.intersection(entry.options.split(',')),
                'unsupported existing fstab entry')
        require(not active or active[0].target == entry.target, 'live and persistent mount disagree')
        require(record.owner in (None, name), 'device belongs to another managed location')
        conflict = ('managed' if record.owner else 'adoption required') if entry.target == target else 'migration required'
    elif active:
        require(False, 'device mounted without matching persistent entry; unmount safely before enrollment')
    return d, conflict


def plan_enrollment(manifest, name, device, host, home, kind, policy=None, hosts=None, public=False):
    require(host in HOSTS and kind in BLOCK, 'invalid personal host or drive kind')
    scope = hosts if hosts is not None else ([host] if kind == 'internal' else 'all-personal')
    require(kind != 'internal' or scope == [host], 'internal device must be assigned to current host')
    backend = {'kind': kind, 'hosts': scope, 'filesystem': device['fstype'],
               'mountPolicy': policy or ('always' if kind == 'internal' else 'on-demand')}
    if public:
        backend['uuid'] = device['uuid']
    else:
        backend['identityRef'] = 'drive-' + name
    updated = copy.deepcopy(manifest)
    location = updated['locations'].setdefault(name, {'backupExclude': True, 'backends': []})
    existing = location['backends']
    if existing:
        require(existing == [backend], 'existing registration; explicit replacement required')
    else:
        existing.append(backend)
    validate(updated)
    return updated, {'name': name, 'target': target_for(home, name), 'kind': kind,
                     'hosts': scope, 'filesystem': backend['filesystem'],
                     'mountPolicy': backend['mountPolicy'],
                     'identityMode': 'public UUID' if public else 'Vault reference'}


def plan_unenroll(manifest, name):
    updated = copy.deepcopy(manifest)
    require(name in updated['locations'], 'unknown location')
    location = updated['locations'][name]
    require(all(b['kind'] in BLOCK for b in location['backends']),
            'only block registrations can be removed by this workflow')
    affected = [b['hosts'] for b in location['backends']]
    location['backends'] = []
    validate(updated)
    return updated, affected


def publish_manifest(path, expected, updated, recheck):
    """Atomic manifest-only publication, with cooperating writer lock."""
    path = Path(path)
    owner = os.getuid()
    trusted_directory(path.parent, owner)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    staged = None
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        require(snapshot(path, owner) == expected, 'manifest changed; repeat preview')
        validate(updated)
        if json.loads(expected.content) == updated:
            return False
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.locations-', delete=False) as stream:
            staged = Path(stream.name)
            stream.write((json.dumps(updated, indent=2) + '\n').encode())
            stream.flush()
            os.fchmod(stream.fileno(), expected.mode)
            os.fsync(stream.fileno())
        require(load(staged) == updated, 'staged manifest validation failed')
        recheck()
        require(snapshot(path, owner) == expected, 'manifest changed; repeat preview')
        os.replace(staged, path)
        sync_directory(path.parent)
        return True
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
        os.close(fd)


def discover():
    result = subprocess.run(['/usr/bin/lsblk', '--json', '--paths', '--tree',
                             '--output', 'NAME,TYPE,MAJ:MIN,UUID,FSTYPE,LABEL,PARTUUID,PARTLABEL,SIZE,TRAN,MOUNTPOINTS,RO'],
                            check=True, capture_output=True, text=True, timeout=15)
    return json.loads(result.stdout)


def probe(device, use_sudo):
    command = ['/usr/sbin/blkid', '-p', '-o', 'export', device]
    if use_sudo:
        command = ['/usr/bin/sudo', '-n', '--'] + command
    result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=15)
    return dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('discover')
    sub.add_parser('list')
    enroll = sub.add_parser('enroll')
    enroll.add_argument('name')
    kind = enroll.add_mutually_exclusive_group(required=True)
    kind.add_argument('--internal', action='store_true')
    kind.add_argument('--portable', action='store_true')
    identity = enroll.add_mutually_exclusive_group()
    identity.add_argument('--public-uuid', action='store_true')
    identity.add_argument('--vault', action='store_true')
    enroll.add_argument('--device')
    enroll.add_argument('--vault-password-file', type=Path)
    enroll.add_argument('--host', action='append', choices=HOSTS)
    enroll.add_argument('--mount', choices=['always', 'on-demand'])
    enroll.add_argument('--probe-with-sudo', action='store_true',
                        help='explicitly permit sudo -n for read-only blkid probing')
    enroll.add_argument('--dry-run', action='store_true')
    enroll.add_argument('--yes', action='store_true')
    unenroll = sub.add_parser('unenroll')
    unenroll.add_argument('name')
    unenroll.add_argument('--dry-run', action='store_true')
    unenroll.add_argument('--yes', action='store_true')
    args = parser.parse_args()
    try:
        host = socket.gethostname().split('.')[0]
        require(os.getuid() != 0 and host in HOSTS, 'run as the personal account on a configured host')
        account = pwd.getpwuid(os.getuid())
        require(account.pw_name == 'jonas', 'wrong personal account')
        home = account.pw_dir
        path = Path(__file__).resolve().with_name('locations.json')
        expected = snapshot(path, os.getuid())
        manifest = load(path)
        require(json.loads(expected.content) == manifest, 'manifest changed while reading')
        validate(manifest)
        if args.command == 'discover':
            devices, _ = flatten(discover())
            # Local interactive discovery only; never commit this output.
            print(json.dumps([d for d in devices.values() if d.get('type') == 'part'], indent=2))
            return 0
        if args.command == 'list':
            for name, location in manifest['locations'].items():
                print(name, json.dumps([{k: b[k] for k in ('kind', 'hosts') if k in b}
                                        for b in location['backends']]))
            return 0
        if args.command == 'enroll':
            if args.device is None:
                require(sys.stdin.isatty(), 'select --device in noninteractive mode')
                devices, _ = flatten(discover())
                choices = [d for d in devices.values() if d.get('type') == 'part']
                for index, d in enumerate(choices, 1):
                    print(f"{index}: {d.get('name')} {d.get('size')} {d.get('fstype')}")
                index = int(input('Select partition number: '))
                require(1 <= index <= len(choices), 'invalid selection')
                args.device = choices[index - 1]['name']
            device = os.path.realpath(args.device)
            require(device.startswith('/dev/'), 'select a device under /dev')
            def inspect():
                return select(discover(), read_mounts(), Path('/etc/fstab').read_text(),
                              device, home, args.name)
            selected, conflict = inspect()
            updated, preview = plan_enrollment(manifest, args.name, selected, host, home,
                                               'internal' if args.internal else 'portable',
                                               args.mount, args.host, args.public_uuid)
            preview['existingFstab'] = conflict
            print(json.dumps(preview, indent=2))
            if args.dry_run:
                return 0

            def recheck():
                current, current_conflict = inspect()
                require(current == selected and current_conflict == conflict, 'device state changed; repeat preview')
                probed = probe(device, args.probe_with_sudo)
                require(probed.get('UUID', '').lower() == selected['uuid'].lower()
                        and probed.get('TYPE') == selected['fstype'], 'filesystem probe disagrees with preview')
                require(inspect() == (selected, conflict), 'device state changed after probe')
        else:
            updated, affected = plan_unenroll(manifest, args.name)
            print(json.dumps({'name': args.name, 'affectedHostScopes': affected,
                              'operation': 'remove registration only; retain Vault identity until all hosts are safely cleaned up'}, indent=2))
            if args.dry_run:
                return 0
            def recheck():
                pass
        require(args.yes or (sys.stdin.isatty() and input('Type yes to confirm configuration-only change: ') == 'yes'),
                'not confirmed; no registration written')
        if args.command == 'enroll':
            from vault_enroll import Vault, update_identity, publish_pair
            private_refs = any('identityRef' in b or 'sourceRef' in b
                               for loc in updated['locations'].values() for b in loc['backends'])
            if private_refs:
                vault_path = path.parent.parent / 'ansible/vault/secrets.vault'
                vault_before = snapshot(vault_path, os.getuid())
                require(vault_before.content.startswith(b'$ANSIBLE_VAULT;'), 'expected encrypted Vault')
                vault = Vault(args.vault_password_file)
                data = vault.read(vault_path)
                require(snapshot(vault_path, os.getuid()) == vault_before, 'Vault changed while reading')
                if args.public_uuid:
                    identities = data.get('storage_identities', {})
                    require(isinstance(identities, dict), 'invalid Vault identity mapping')
                    validate(updated, identities)
                    def checked():
                        recheck()
                        require(snapshot(vault_path, os.getuid()) == vault_before, 'Vault changed; repeat preview')
                    changed = publish_manifest(path, expected, updated, checked)
                else:
                    new_data = update_identity(manifest, updated, data, args.name, selected['uuid'])
                    if new_data == data:
                        def checked():
                            recheck()
                            require(snapshot(vault_path, os.getuid()) == vault_before, 'Vault changed; repeat preview')
                        changed = publish_manifest(path, expected, updated, checked)
                    else:
                        changed = publish_pair(vault_path, vault_before, vault, new_data,
                                               lambda: publish_manifest(path, expected, updated, recheck), recheck,
                                               lambda: snapshot(path, os.getuid()) == expected)
            else:
                changed = publish_manifest(path, expected, updated, recheck)
        else:
            changed = publish_manifest(path, expected, updated, recheck)
        print('Manifest updated.' if changed else 'No change.')
        print('Review and commit the manifest locally; distribute to affected hosts.')
        print('Do not deploy this incomplete feature yet. Adoption/migration and safe cleanup require separate review.')
        return 0
    except (ManifestError, TransactionError, OSError, ValueError, KeyError, ImportError, subprocess.SubprocessError) as error:
        print(str(error) if isinstance(error, (ManifestError, TransactionError))
              else 'storage enrollment refused; inspect local device and configuration state', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
