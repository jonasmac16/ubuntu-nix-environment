"""Static checks for the shared Zsh and Starship configuration."""

from pathlib import Path

repo = Path(__file__).resolve().parent.parent
common = (repo / "home/common.nix").read_text()

assert "./shell" in common
assert "programs.zsh = {" in common
assert "package = null;" in common
assert "enableCompletion = true;" in common
assert "autosuggestion.enable = true;" in common
assert "syntaxHighlighting.enable = true;" in common
assert "nix-daemon.sh" in common
assert ".nix-profile/bin" in common
assert "hm-session-vars.sh" in common
assert "programs.starship = {" in common
assert "enableBashIntegration = true;" in common
assert "enableZshIntegration = true;" in common
assert 'palette = "catppuccin_mocha";' in common
assert 'peach = "#fab387";' in common
assert 'base = "#1e1e2e";' in common

print("Zsh initialization, Nix profile, Starship integrations and Mocha palette checks passed.")
