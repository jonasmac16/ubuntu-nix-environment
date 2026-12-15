"""Offline settings and pin regression tests."""
import os
from pathlib import Path
import subprocess
import tempfile

repo = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as tmp:
    config = Path(tmp) / ".config/bmrc-hpc-local/settings.conf"
    config.parent.mkdir(parents=True)
    config.write_text("BMRC_WELL=/well/example\nBMRC_POLICY_APPROVED=yes\n")
    config.chmod(0o600)
    env = {"HOME": tmp, "PATH": os.defpath}
    cmd = ["bash", "-c", 'set -eu; repo=$1; die() { echo "$*" >&2; exit 1; }; '
           'source "$repo/scripts/hpc-settings"; load_hpc_settings; '
           'printf "%s\\n" "$BMRC_WELL" "$BMRC_NIX_SHA256" "$BMRC_NIX_PORTABLE"', "bash", str(repo)]
    result = subprocess.check_output(cmd, env=env, text=True).splitlines()
    assert result[0] == "/well/example"
    assert result[1] == "b409c55904c909ac3aeda3fb1253319f86a89ddd1ba31a5dec33d4a06414c72a"
    assert result[2] == "/well/example/.local/bin/nix-portable-v012"
    assert subprocess.check_output(cmd, env=dict(env, BMRC_WELL="/well/override"), text=True).startswith("/well/override\n")
    assert subprocess.run(cmd, env=dict(env, BMRC_NIX_SHA256="bad")).returncode != 0
    config.write_text("UNKNOWN=bad\n")
    assert subprocess.run(cmd, env=env).returncode != 0
