"""Exercise interactive startup ordering and noninteractive isolation."""
import os
from pathlib import Path
import subprocess
import tempfile

repo = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    fragment = home / ".config/bmrc-hpc/bash-init"
    fragment.parent.mkdir(parents=True)
    (home / ".bashrc").write_text('export NATIVE_INIT=yes\nPATH=/usr/bin:/bin\nexport LC_ALL=C LANG=C LOCALE_ARCHIVE=/native/archive\n')
    fragment.write_text('echo "INIT:$NATIVE_INIT:$PATH:$LANG:${LC_ALL-unset}:$LOCALE_ARCHIVE"\nBMRC_HPC_INITIALIZED=yes\n')
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=str(home / ".config"),
               BMRC_HPC_PROFILE_BIN="/test/profile/bin", TERM="dumb")
    env.pop("BMRC_HPC_INITIALIZED", None)
    env["LOCALE_ARCHIVE"] = "/test/nix/archive"
    env["LC_ALL"] = "C"
    rc = str(repo / "scripts/hpc-bashrc")
    result = subprocess.run(
        ["bash", "--rcfile", rc, "-i", "-c", 'source "$1"; echo DONE', "bash", rc],
        env=env, capture_output=True, text=True, check=True,
    )
    assert result.stdout.splitlines() == ["INIT:yes:/test/profile/bin:/usr/bin:/bin:en_GB.UTF-8:unset:/test/nix/archive", "DONE"]
    result = subprocess.run(
        ["bash", "--rcfile", rc, "-c", "echo DONE"],
        env=env, capture_output=True, text=True, check=True,
    )
    assert result.stdout.strip() == "DONE"
