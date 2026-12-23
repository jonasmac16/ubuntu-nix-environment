"""Root-only credential bundle publication primitive.

No mount operations. Callers must own the trusted root directory, serialize
operations, verify inactive units and coordinate fstab/identity rollback.
Existing different credentials are refused; rotation is a separate reviewed
operation. Never log bytes or include them in exception messages.
"""

import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

from manifest import require, matches

FILES = {'smb', 'identity', 'known_hosts'}


def verify_ssh_bytes(identity, known_hosts):
    """Use distro ssh-keygen on anonymous Linux memory files, not disk."""
    for data, args in ((identity, ['-y', '-P', '']), (known_hosts, ['-l'])):
        fd = os.memfd_create('storage-key-check', os.MFD_CLOEXEC)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(os.dup(fd), 'wb') as stream:
                stream.write(data)
            os.lseek(fd, 0, os.SEEK_SET)
            result = subprocess.run(['/usr/bin/ssh-keygen', *args, '-f', f'/proc/self/fd/{fd}'],
                                    pass_fds=(fd,), stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    timeout=10)
            require(result.returncode == 0, 'SSHFS key invalid or requires a passphrase')
        finally:
            os.close(fd)


def trusted_dir(path, owner):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and (info.st_uid, info.st_gid) == owner
            and stat.S_IMODE(info.st_mode) == 0o700, 'unsafe credential directory')


def read_private(path, owner):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and (info.st_uid, info.st_gid) == owner
                and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600,
                'unsafe credential file')
        return stream.read()


def inspect_bundle(base, name, files, owner=(0, 0)):
    """Return True if missing; refuse different or foreign existing state."""
    require(matches(r'[A-Za-z][A-Za-z0-9_-]{0,63}', name), 'invalid credential name')
    require(set(files) in ({'smb'}, {'identity', 'known_hosts'})
            and all(isinstance(data, bytes) and data for data in files.values()),
            'invalid credential bundle')
    base = Path(base)
    trusted_dir(base, owner)
    target = base / name
    try:
        trusted_dir(target, owner)
    except FileNotFoundError:
        return True
    require({p.name for p in target.iterdir()} == set(files), 'foreign credential files; review manually')
    require(all(read_private(target / filename, owner) == data for filename, data in files.items()),
            'credential rotation requires separate reviewed operation')
    return False


def publish_bundle(base, name, files, check=False, owner=(0, 0), verify=verify_ssh_bytes):
    """Publish a complete new private directory or return an unchanged result.

    The base must already exist and be trusted. No overwrite of existing
    credential directories is permitted. A cooperating caller must lock
    across the full provisioning transaction; root can otherwise race.
    """
    base = Path(base)
    missing = inspect_bundle(base, name, files, owner)
    if 'identity' in files:
        verify(files['identity'], files['known_hosts'])
    if check or not missing:
        return missing
    staged = Path(tempfile.mkdtemp(prefix='.storage-credentials-', dir=base))
    try:
        trusted_dir(staged, owner)
        for filename, data in files.items():
            fd = os.open(staged / filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            require(read_private(staged / filename, owner) == data, 'credential staging verification failed')
        from transaction import sync_directory
        sync_directory(staged)
        require(inspect_bundle(base, name, files, owner), 'credential state changed before publication')
        os.rename(staged, base / name)
        sync_directory(base)
        require(not inspect_bundle(base, name, files, owner), 'credential publication verification failed')
        return True
    finally:
        # Only the private staging directory created by this invocation.
        if staged.exists():
            shutil.rmtree(staged)
