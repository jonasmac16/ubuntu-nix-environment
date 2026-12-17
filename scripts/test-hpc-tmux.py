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
assert 'reload-config)' in script
assert 'bind r run-shell -b ' in script
assert 'exec env -u TMUX ' in script
assert 'if [[ $1 == reload-config ]]; then' in script
assert 'source-file "$conf"\n  exit 0' in script
bindings = (repo / "home/terminal/tmux-bindings.conf").read_text()
for binding in (
    "unbind C-b", "set -g prefix C-a", "bind C-a send-prefix",
    "bind '|' split-window -h", "bind - split-window -v",
    "unbind %", "set -g allow-rename off",
    "set-window-option -g automatic-rename off",
):
    assert binding in bindings
for key, direction in (("Left", "L"), ("Right", "R"), ("Up", "U"), ("Down", "D")):
    assert f"bind -n M-{key} select-pane -{direction}" in bindings
desktop = (repo / "home/terminal/tmux.nix").read_text()
hpc = (repo / "home/profiles/hpc.nix").read_text()
assert "pkgs.tmuxPlugins.catppuccin" in desktop
assert "builtins.readFile ./tmux-bindings.conf" in desktop
assert "builtins.readFile ../terminal/tmux-bindings.conf" in hpc
assert "programs.tmux" not in hpc
assert "bind r source-file" in desktop
assert "./tmux.nix" in (repo / "home/terminal/default.nix").read_text()
subprocess.run(["bash", "-n", str(repo / "scripts/tmux-hpc")], check=True)
