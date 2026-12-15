"""Exercise actual session startup and argument forwarding."""
import os
from pathlib import Path
import subprocess
import tempfile

helper = Path(__file__).with_name("hpc-session-start")
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    config = root / "home-files/.config/bmrc-hpc"
    config.mkdir(parents=True)
    archive = root / "archive"
    archive.touch()
    (config / "locale-archive").write_text(str(archive) + "\n")
    env = dict(os.environ, LC_ALL="C")
    cmd = ["bash", str(helper), tmp, "-c",
           'printf "%s\\n" "$LOCALE_ARCHIVE" "$LANG" "${LC_ALL-unset}" "$1"',
           "bash", "argument with spaces"]
    out = subprocess.check_output(cmd, env=env, text=True).splitlines()
    assert out == [str(archive), "en_GB.UTF-8", "unset", "argument with spaces"]
    (config / "locale-archive").unlink()
    assert subprocess.check_output(["bash", str(helper), tmp, "-c", "echo OK"], text=True).strip() == "OK"
