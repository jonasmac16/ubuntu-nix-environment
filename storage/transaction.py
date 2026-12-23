"""Atomic fstab publication primitive; callers own mount state and activation.

Use only with trusted root-owned parent and backup directories. The caller
must serialize feature operations, revalidate mount state and use distro
findmnt verification. A noncooperating administrator can still race the
last comparison and rename; never treat this as a lock on external editors.
"""

from dataclasses import dataclass
import os
from pathlib import Path
import stat
import tempfile


class TransactionError(RuntimeError):
    pass


@dataclass(frozen=True)
class Snapshot:
    content: bytes
    device: int
    inode: int
    uid: int
    gid: int
    mode: int
    mtime_ns: int
    ctime_ns: int


def snapshot(path, owner=0):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_uid != owner or before.st_mode & 0o022):
            raise TransactionError('unsafe fstab file; review manually')
        content = stream.read()
        after = os.fstat(stream.fileno())
        if (before.st_mtime_ns, before.st_ctime_ns, before.st_size) != (
                after.st_mtime_ns, after.st_ctime_ns, after.st_size):
            raise TransactionError('fstab changed while reading; retry review')
    return Snapshot(content, after.st_dev, after.st_ino, after.st_uid, after.st_gid,
                    stat.S_IMODE(after.st_mode), after.st_mtime_ns, after.st_ctime_ns)


def trusted_directory(path, owner, private=False):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != owner
            or info.st_mode & 0o022 or (private and stat.S_IMODE(info.st_mode) != 0o700)):
        raise TransactionError('unsafe fstab transaction directory')


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish(path, expected, content, backup_dir, verify, owner=0):
    """Validate and atomically publish bytes, retaining a private old copy.

    Return (new snapshot, backup path), or (expected, None) for a no-op.
    verify receives a staged file path and must raise on validation failure.
    A rollback uses the same function with the returned snapshot as expected
    and the reviewed original bytes as content; never overwrite later edits.
    No systemd reload, mount or unmount is performed here.
    """
    path, backup_dir = Path(path), Path(backup_dir)
    trusted_directory(path.parent, owner)
    trusted_directory(backup_dir, owner, private=True)
    if snapshot(path, owner) != expected:
        raise TransactionError('fstab changed since review; refusing publication')
    if not isinstance(content, bytes):
        raise TransactionError('candidate must be bytes')
    if content == expected.content:
        return expected, None
    staged = None
    backup = None
    try:
        with tempfile.NamedTemporaryFile(prefix='.storage-fstab-', dir=path.parent, delete=False) as stream:
            staged = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        verify(staged)
        if staged.read_bytes() != content:
            raise TransactionError('staged candidate changed during verification')
        if snapshot(path, owner) != expected:
            raise TransactionError('fstab changed during verification; refusing publication')
        with tempfile.NamedTemporaryFile(prefix='fstab-', suffix='.bak', dir=backup_dir, delete=False) as stream:
            backup = Path(stream.name)
            stream.write(expected.content)
            stream.flush()
            os.fsync(stream.fileno())
        sync_directory(backup_dir)
        fd = os.open(staged, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            info = os.fstat(fd)
            if (info.st_uid, info.st_gid) != (expected.uid, expected.gid):
                os.fchown(fd, expected.uid, expected.gid)
            os.fchmod(fd, expected.mode)
            os.fsync(fd)
        finally:
            os.close(fd)
        if snapshot(path, owner) != expected:
            raise TransactionError('fstab changed before publication; refusing replacement')
        os.replace(staged, path)
        sync_directory(path.parent)
        result = snapshot(path, owner)
        if result.content != content:
            raise TransactionError('fstab changed after publication; manual recovery required')
        return result, backup
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
        # A completed backup is deliberately retained even if publication
        # fails. The caller can inspect it without losing the old state.
