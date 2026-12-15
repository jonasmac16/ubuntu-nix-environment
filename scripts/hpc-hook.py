"""Manage only the explicitly marked native Bash startup block."""
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys
import tempfile

START = "# BEGIN BMRC HPC"
END = "# END BMRC HPC"


def edit(path, repo, mode, backup):
    if path.is_symlink():
        raise ValueError("Refusing symlinked .bashrc")
    exists = path.exists()
    if exists:
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
            raise ValueError("Unsafe .bashrc")
    old = path.read_bytes() if exists else b""
    lines = old.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == START.encode()]
    ends = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == END.encode()]
    if len(starts) != len(ends) or len(starts) > 1 or (starts and starts[0] >= ends[0]):
        raise ValueError("Ambiguous BMRC hook markers")
    block = (START + "\n"
             'if [[ $- == *i* && ${BMRC_HPC_SESSION:-0} != 1 && ${BMRC_HPC_SKIP:-0} != 1 ]]; then\n'
             "    _bmrc_enter=" + shlex.quote(str(repo / "scripts/enter-hpc")) + "\n"
             '    if [[ -x $_bmrc_enter ]]; then "$_bmrc_enter" || :; fi\n'
             "    unset _bmrc_enter\nfi\n" + END + "\n").encode()
    if starts:
        new = b"".join(lines[:starts[0]]) + (block if mode == "enable" else b"") + b"".join(lines[ends[0]+1:])
    elif mode == "enable":
        new = old + (b"\n" if old and not old.endswith(b"\n") else b"") + block
    else:
        new = old
    if new == old:
        return
    if exists:
        with (backup / "bashrc-before-hook").open("xb") as f:
            f.write(old)
        (backup / "bashrc-before-hook").chmod(0o600)
    fd, name = tempfile.mkstemp(prefix=".bashrc.bmrc-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(new)
            os.fchmod(f.fileno(), stat.S_IMODE(info.st_mode) if exists else 0o600)
        subprocess.run(["/bin/bash", "-n", name], check=True)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


if __name__ == "__main__":
    mode, home, repo, backup = sys.argv[1:]
    if mode not in ("enable", "disable"):
        raise ValueError("Unknown hook mode")
    edit(Path(home) / ".bashrc", Path(repo), mode, Path(backup))
