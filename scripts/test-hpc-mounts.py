"""Check synthetic root mount plan without invoking Bubblewrap."""
from pathlib import Path
import subprocess

helper = Path(__file__).with_name("hpc-mounts")
out = subprocess.check_output(
    ["bash", "-c", 'source "$1"; store_dir=/home/test/.nix-portable; '
     'physical="$store_dir/nix/store"; hpc_mounts; printf "%s\\n" "${mounts[@]}"',
     "bash", str(helper)], text=True,
).splitlines()
assert out[:2] == ["--tmpfs", "/"]
assert out[-5:] == ["--dir", "/nix", "--ro-bind", "/home/test/.nix-portable/nix/store", "/nix/store"]
assert not any(out[i:i+3] == ["--bind", "/", "/"] for i in range(len(out)))
