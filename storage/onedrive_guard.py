"""Read-only activation gate for the manifest-selected OneDrive sync root."""

import argparse
import os
from pathlib import Path
import re
import socket
import stat
import sys


class MigrationError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise MigrationError(message)


def mount_table():
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        left, right = line.split(' - ', 1)
        target = re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), left.split()[4])
        yield Path(target), right.split()[0]


def beneath(path, root):
    return path == root or root in path.parents


def check_path(path, mounts, missing=False):
    require(path.is_absolute() and '..' not in path.parts, 'unsafe migration path')
    require(not any(fs == 'autofs' and beneath(path, target) for target, fs in mounts),
            'automounted migration path; refusing access')
    for part in reversed(path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            require(missing, 'migration directory missing')
            continue
        require(stat.S_ISDIR(info.st_mode), 'symlink or non-directory in migration ancestry')


def check_migration(home, marker, config_file, expected, host, uid, mounts, root_uid=0):
    """No writes or sync commands; fixtures may inject mount table and UID."""
    home, marker, config_file = map(Path, (home, marker, config_file))
    root = home / 'Storage'
    target = root / 'OneDrive'
    mounts = list(mounts)
    require(not any(beneath(path, target) or path == root for path, _ in mounts),
            'mount at or below OneDrive or Storage; review migration')
    for path in (target, marker, config_file):
        require(beneath(path, home), 'migration path outside account home')
        check_path(path, mounts, missing=path == config_file)
    root_info = root.lstat()
    require(stat.S_ISDIR(root_info.st_mode) and root_info.st_uid == root_uid
            and stat.S_IMODE(root_info.st_mode) == 0o755, 'Storage root is not protected')
    info = target.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == uid
            and info.st_mode & stat.S_IWUSR and info.st_mode & stat.S_IXUSR
            and os.access(target, os.R_OK | os.W_OK | os.X_OK),
            'OneDrive is not a real writable user-owned sync directory')
    info = marker.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == uid
            and stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink == 1,
            'invalid local OneDrive migration approval marker')
    require(marker.read_text() == f'{host}\n{target}\n', 'OneDrive migration approval does not match host and path')
    # Even if Home Manager backupFileExtension is configured, never silently
    # replace an unmanaged config. A prior identical store link is safe.
    try:
        info = config_file.lstat()
    except FileNotFoundError:
        return
    require(stat.S_ISLNK(info.st_mode), 'existing OneDrive config requires manual reconciliation')
    link = Path(os.readlink(config_file))
    require(link.is_absolute() and beneath(link, Path('/nix/store')) and '..' not in link.parts,
            'existing OneDrive config is not a managed store link')
    require(config_file.read_bytes() == expected.read_bytes(),
            'existing OneDrive config differs; review and reconcile before activation')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host')
    parser.add_argument('home', type=Path)
    parser.add_argument('marker', type=Path)
    parser.add_argument('config_file', type=Path)
    parser.add_argument('expected', type=Path)
    args = parser.parse_args()
    try:
        require(socket.gethostname().split('.')[0] == args.host, 'wrong host for OneDrive migration')
        require(os.getuid() != 0, 'OneDrive activation must run as the personal account')
        check_migration(args.home, args.marker, args.config_file, args.expected,
                        args.host, os.getuid(), mount_table())
    except (MigrationError, OSError, UnicodeError) as error:
        print(f'OneDrive activation refused: {error if isinstance(error, MigrationError) else "missing or unreadable migration prerequisite"}. See docs/storage.md.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
