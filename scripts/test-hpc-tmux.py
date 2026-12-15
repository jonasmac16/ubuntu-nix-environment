"""Offline checks for argument forwarding and dedicated socket policy."""
from pathlib import Path
import subprocess

repo = Path(__file__).resolve().parent.parent
script = (repo / "scripts/tmux-hpc").read_text()
assert 'set -- new-session -A -s hpc' in script
assert 'source-file "$conf"' in script
assert 'exec /usr/bin/tmux -L bmrc-hpc "${global[@]}" "$@"' in script
assert '-L*|-S*|-f*)' in script
assert ' -f "$conf" "${global[@]}" "$@"' in script
subprocess.run(["bash", "-n", str(repo / "scripts/tmux-hpc")], check=True)
