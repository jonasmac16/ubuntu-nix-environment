"""Non-triggering mount-table status and explicit, read-only access guard."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import pwd
import re
import socket
import subprocess
import sys


@dataclass(frozen=True)
class Mount:
    id: str
    device: str
    root: str
    target: str
    filesystem: str
    options: tuple
    source: str = ""


def unescape(value):
    return re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), value)


def parse_mounts(text):
    result = []
    for line in text.splitlines():
        left, right = line.split(' - ', 1)
        fields = left.split()
        fs, source, _ = right.split(maxsplit=2)
        result.append(Mount(fields[0], fields[2], unescape(fields[3]),
                            unescape(fields[4]), fs, tuple(fields[5].split(',')), unescape(source)))
    return result


def read_mounts():
    return parse_mounts(Path('/proc/self/mountinfo').read_text())


def below(path, root):
    return path == root or path.startswith(root + '/')


def classify(root, name, backend, mounts, devices):
    """No target path access; return (status, verified mount or None)."""
    target = root + '/' + name
    exact = [m for m in mounts if m.target == target]
    actual = [m for m in exact if m.filesystem != 'autofs']
    if any(m.target == root or (m.target != target and below(m.target, target))
           or (m.filesystem == 'autofs' and m.target != target and below(target, m.target))
           for m in mounts):
        return 'wrong source or overlapping mount', None
    if backend is None:
        return ('wrong source' if exact else 'unconfigured'), None
    if backend['kind'] == 'sync':
        return ('wrong source' if exact else 'sync configured (unverified)'), None
    if not actual:
        return ('automount armed' if exact else 'absent'), None
    if len(actual) != 1:
        return 'wrong source', None
    mount = actual[0]
    # Never infer identity from a matching path or an fstab marker alone.
    from manifest import NETWORK, ManifestError, network_source
    if 'source' not in backend:
        return 'identity unavailable', None
    kind = backend['kind']
    if kind in NETWORK:
        expected_types = {'nfs': ('nfs', 'nfs4'), 'smb': ('cifs', 'smb3'),
                          'sshfs': ('fuse.sshfs',)}
        if mount.filesystem not in expected_types[kind] or mount.root != '/':
            return 'wrong source', None
        try:
            source = network_source(kind, mount.source.removeprefix('sshfs#') if kind == 'sshfs'
                                    else mount.source, name)
            expected = network_source(kind, backend['source'], name)
        except ManifestError:
            return 'wrong source', None
        if (source.casefold() != expected.casefold() if kind == 'smb' else source != expected):
            return 'wrong source', None
        return 'mounted expected source', mount
    if backend['filesystem'] == 'btrfs':
        return 'identity unavailable', None
    filesystem = backend['filesystem']
    expected_type = 'ntfs3' if filesystem == 'ntfs' else filesystem
    matches = [d for d in devices if isinstance(d.get('uuid'), str)
               and d['uuid'].lower() == backend['source'].lower()]
    if len(matches) != 1:
        return 'identity unavailable', None
    device = matches[0]
    if (mount.device != device.get('maj:min') or mount.filesystem != expected_type
            or device.get('fstype') != filesystem or mount.root != '/'):
        return 'wrong source', None
    return 'mounted expected source', mount


def read_devices():
    result = subprocess.run(['/usr/bin/lsblk', '--json', '--list', '--output',
                             'UUID,MAJ:MIN,FSTYPE'], capture_output=True, text=True,
                            check=True, timeout=10)
    return json.loads(result.stdout)['blockdevices']


def check_access(target, mount, writable):
    """Explicit access only after identity check; never invoke mount or write."""
    if writable and 'ro' in mount.options:
        return False
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for part in Path(target).parts[1:]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                            dir_fd=fd)
            os.close(fd)
            fd = child
        info = Path(f'/proc/self/fdinfo/{fd}').read_text()
        if not any(line.split() == ['mnt_id:', mount.id] for line in info.splitlines()):
            return False
        mode = os.R_OK | os.X_OK | (os.W_OK if writable else 0)
        return os.access('.', mode, dir_fd=fd)
    finally:
        os.close(fd)


def require_location(root, name, backend, mounts, devices, writable=True,
                     access=check_access, reread=read_mounts):
    state, mount = classify(root, name, backend, mounts, devices)
    if mount is None:
        return state, False
    try:
        if not access(root + '/' + name, mount, writable):
            return 'inaccessible', False
        _, current = classify(root, name, backend, reread(), devices)
        if current != mount:
            return 'mount changed during verification', False
    except OSError:
        return 'inaccessible', False
    return state, True


def main():
    from manifest import ManifestError, load
    from runtime_identity import read

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--host', required=True)
    parser.add_argument('--home', required=True)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('status')
    guard = sub.add_parser('require')
    guard.add_argument('name')
    guard.add_argument('--read-only', action='store_true', help='do not require write access')
    args = parser.parse_args()
    try:
        if (os.getuid() == 0 or socket.gethostname().split('.')[0] != args.host
                or pwd.getpwuid(os.getuid()).pw_dir != args.home):
            raise ValueError('run as the configured personal account on the selected host')
        effective = read(load(args.manifest), args.host)
        mounts = read_mounts()
        devices = read_devices() if any(b and b['kind'] in ('internal', 'portable')
                                        and 'source' in b for b in effective.values()) else []
        root = args.home + '/Storage'
        if args.command == 'status':
            for name, backend in effective.items():
                state, _ = classify(root, name, backend, mounts, devices)
                print(f'{name}: {state}')
            return 0
        if args.name not in effective:
            raise ValueError('unknown storage location')
        state, ok = require_location(root, args.name, effective[args.name], mounts, devices,
                                     writable=not args.read_only)
        print(f'{args.name}: {state}', file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    except (ManifestError, OSError, ValueError, KeyError, subprocess.SubprocessError):
        print('storage verification failed; inspect local configuration and device state', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
