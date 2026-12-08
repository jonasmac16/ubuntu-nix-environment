"""Regression tests for shared Catppuccin theme invariants."""

import re
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
palette_source = (repo / "home/desktop/catppuccin-palette.nix").read_text()

flavours = re.findall(r"^  (latte|frappe|macchiato|mocha) = \\{", palette_source, re.M)
assert flavours == ["latte", "frappe", "macchiato", "mocha"], flavours
for value in [
    'base = "#1e1e2e";',
    'mantle = "#181825";',
    'crust = "#11111b";',
    'surface2 = "#585b70";',
    'text = "#cdd6f4";',
    'peach = "#fab387";',
]:
    assert value in palette_source, value

extensions = (repo / "home/desktop/extensions.nix").read_text()
assert '"#fab387"' in extensions
assert '"#1e1e2e"' in extensions
assert "isActive && !isAddButton" in extensions

panels = (repo / "home/desktop/panels.nix").read_text()
assert 'systemColor = "backgroundColor";' in panels
assert 'systemColor = "textColor";' in panels
assert 'systemColorSet = "View";' in panels
assert panels.count("sourceType = 1;") == 2
assert "custom = palette." not in panels
assert "alpha = 0.8;" in panels
assert "blurBehind = true;" in panels
assert "shadow = true;" in panels

terminal = (repo / "home/desktop/alacritty.nix").read_text()
assert "opacity = 0.8" in terminal
assert "blur = true" in terminal
konsole = (repo / "home/desktop/tools.nix").read_text()
assert "catppuccin-" in konsole and ".colorscheme" in konsole
assert "colorScheme =" in konsole
assert 'TerminalApplication = "/usr/bin/alacritty";' in konsole

# Yazi marker glyphs must retain contrast against their semantic backgrounds
# for every flavour; identical foreground/background values hide the marker.
yazi = (repo / "home/terminal/yazi.nix").read_text()
for marker, colour in [
    ("marker_selected", "green"),
    ("marker_copied", "yellow"),
    ("marker_cut", "red"),
]:
    block = re.search(rf"{marker} = \\{{(.*?)\\}};", yazi, re.S)
    assert block, marker
    assert "fg = palette.base;" in block.group(1), marker
    assert f"bg = palette.{colour};" in block.group(1), marker

for relative in [
    "home/desktop/appearance.nix",
    "home/desktop/tools.nix",
    "home/desktop/panels.nix",
    "home/desktop/kwin/rounded-corners.nix",
    "home/desktop/alacritty.nix",
]:
    content = (repo / relative).read_text()
    assert (
        "desktop.theme.catppuccin.flavor" in content or relative.endswith("panels.nix")
    ), relative

print("Catppuccin palette, Peach highlight, system-derived Panel Colorizer colours, terminal settings and Yazi marker contrast checks passed.")
