"""Regression tests for the pinned, data-only Catppuccin KDE integration."""

import hashlib
import json
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
root = repo / "home/desktop/themes/kde-v0.4.0"
manifest = root / "UPSTREAM-SHA1SUMS"
manifest_text = manifest.read_text()
assert "Commit: 6606b5179cfc1e9ba5c3b6b70e15c468e2dddca2" in manifest_text

for line in manifest_text.splitlines():
    line = line.strip()
    if not line or len(line) < 43 or line[40:42] != "  ":
        continue
    expected, relative = line[:40], line[42:]
    path = root / relative
    payload = path.read_bytes()
    git_blob = b"blob " + str(len(payload)).encode() + b"\0" + payload
    actual = hashlib.sha1(git_blob).hexdigest()
    assert actual == expected, f"upstream blob mismatch: {relative}"

global_root = root / "generated/look-and-feel/Classic/Catppuccin-Mocha-Peach"
splash_root = root / "generated/splash/Catppuccin-Mocha-Peach-splash"
aurorae_root = root / "Resources/Aurorae/CatppuccinMocha-Classic"

global_metadata = json.loads((global_root / "metadata.json").read_text())
assert global_metadata["KPlugin"]["Id"] == "Catppuccin-Mocha-Peach"
assert global_metadata["KPlugin"]["Version"] == "0.4.0"
assert global_metadata["KPlugin"]["License"] == "MIT"

splash_metadata = json.loads((splash_root / "metadata.json").read_text())
assert splash_metadata["KPlugin"]["Id"] == "Catppuccin-Mocha-Peach-splash"
assert splash_metadata["KPlugin"]["Version"] == "0.4.0"

aurorae_metadata = json.loads((aurorae_root / "metadata.json").read_text())
assert aurorae_metadata["KPlugin"]["Id"] == "CatppuccinMocha-Classic"
assert aurorae_metadata["KPlugin"]["License"] == "MIT"

defaults = (global_root / "contents/defaults").read_text()
for expected in [
    "ColorScheme=CatppuccinMochaPeach",
    "cursorTheme=catppuccin-mocha-peach-cursors",
    "library=org.kde.kwin.aurorae",
    "theme=__aurorae__svg__CatppuccinMocha-Classic",
    "BorderSize=None",
    "BorderSizeAuto=false",
    "Theme=Catppuccin-Mocha-Peach-splash",
]:
    assert expected in defaults, expected
for forbidden in [
    "plasma-org.kde.plasma.desktop-appletsrc",
    "VirtualDesktops",
    "Krohnkite",
    "Panel",
    "Shortcuts",
    "Autostart",
]:
    assert forbidden not in defaults, forbidden

module = (repo / "home/desktop/kde-theme.nix").read_text()
assert 'flavor == "mocha"' in module
assert 'xdg.dataFile."plasma/look-and-feel/' in module
assert 'xdg.dataFile."aurorae/themes/' in module
assert "pkgs.runCommand" in module
assert "cp -a" not in module
for asset in [
    "preview.png",
    "fullscreenpreview.jpg",
    "splash.png",
    "alldesktops.svg",
    "close.svg",
    "decoration.svg",
    "keepabove.svg",
    "keepbelow.svg",
    "maximize.svg",
    "minimize.svg",
    "restore.svg",
]:
    assert f'"$global/contents/previews/{asset}"' in module or f'"$aurorae/{asset}"' in module, asset
assert "pkgs.kdePackages" not in module
assert "home.packages" not in module

appearance = (repo / "home/desktop/appearance.nix").read_text()
assert "lookAndFeel =" in appearance
assert '"Catppuccin-Mocha-Peach"' in appearance
assert 'widgetStyle = "breeze";' in appearance
assert 'theme = if flavor == "latte" then "breeze" else "breeze-dark";' in appearance

desktop = (repo / "home/desktop/default.nix").read_text()
assert "./kde-theme.nix" in desktop
assert "kwin/rounded-corners.nix" in desktop
assert "kwin/workspaces.nix" in desktop

print("Pinned Catppuccin KDE Mocha Peach assets, source blob integrity, Aurorae/splash assets and data-only runtime boundary passed.")
