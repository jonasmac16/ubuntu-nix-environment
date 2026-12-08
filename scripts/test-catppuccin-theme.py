"""Regression tests for shared Catppuccin theme invariants."""

import re
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
palette_source = (repo / "home/desktop/catppuccin-palette.nix").read_text()

flavours = re.findall(r"^  (latte|frappe|macchiato|mocha) = \{", palette_source, re.M)
assert flavours == ["latte", "frappe", "macchiato", "mocha"], flavours

extensions = (repo / "home/desktop/extensions.nix").read_text()
assert '"#fab387"' in extensions
assert '"#1e1e2e"' in extensions
assert "isActive && !isAddButton" in extensions

assert 'base = "#1e1e2e";' in palette_source
panels = (repo / "home/desktop/panels.nix").read_text()
assert "custom = palette.base" in panels

terminal = (repo / "home/desktop/alacritty.nix").read_text()
assert "opacity = 0.8" in terminal
assert "alpha = 0.8" in panels
assert "blurBehind = true" in panels
assert "blur = true" in terminal
konsole = (repo / "home/desktop/tools.nix").read_text()
assert "catppuccin-${flavor}.colorscheme" in konsole
assert 'colorScheme = "catppuccin-${flavor}";' in konsole
assert 'TerminalApplication = "/usr/bin/alacritty";' in konsole

for relative in [
    "home/desktop/appearance.nix",
    "home/desktop/tools.nix",
    "home/desktop/panels.nix",
    "home/desktop/kwin/rounded-corners.nix",
    "home/desktop/alacritty.nix",
]:
    content = (repo / relative).read_text()
    assert "desktop.theme.catppuccin.flavor" in content, relative

print("Catppuccin flavour, Peach workspace highlight, Mocha Base and Alacritty transparency checks passed.")
