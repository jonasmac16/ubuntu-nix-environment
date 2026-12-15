"""Exclusive cross-node supervisor using POSIX record locks."""
import errno
import fcntl
import os
import signal
import stat
import subprocess
import sys


def run(path, command):
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError("Unsafe lock file")
        if info.st_mode & 0o077:
            raise ValueError("Lock file must be private")
        try:
            fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                print("Another HPC runtime operation is active", file=sys.stderr)
                return 75
            raise
        child = subprocess.Popen(command)
        def forward(signum, frame):
            if child.poll() is None:
                child.send_signal(signum)
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, forward)
        result = child.wait()
        return result if result >= 0 else 128 - result
    finally:
        os.close(fd)


if __name__ == "__main__":
    sys.exit(run(sys.argv[1], sys.argv[2:]))
