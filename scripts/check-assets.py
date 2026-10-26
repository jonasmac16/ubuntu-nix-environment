"""Validate built integration artifacts without activating a user profile."""
import json
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

from PIL import Image

generation = pathlib.Path(sys.argv[1])
files = generation / "home-files"
desktop = (files / ".local/share/workstation/desktop").resolve()
for executable in ["startplasma-wayland", "kwin_wayland", "plasmashell", "konsole", "dolphin", "kate", "spectacle"]:
    assert (desktop / "bin" / executable).is_file(), executable

widgets = ["org.dhruv8sh.kara", "org.kde.windowtitle", "plasmusic-toolbar", "luisbocanegra.panel.colorizer"]
for widget in widgets:
    root = desktop / "share/plasma/plasmoids" / widget
    metadata = json.loads((root / "metadata.json").read_text())
    assert metadata["KPlugin"]["Id"] == widget
    assert metadata["X-Plasma-API-Minimum-Version"].startswith("6.")
    assert (root / "contents/ui/main.qml").is_file()
    ET.parse(root / "contents/config/main.xml")

for module in ["org/dhruv8sh/kara", "org/kde/plasma/panelcolorizer"]:
    matches = list(desktop.glob(f"lib/**/qml/{module}/qmldir"))
    assert matches, f"Missing compiled QML module: {module}"
    plugins = list(matches[0].parent.glob("*.so"))
    assert plugins, f"Missing shared library: {module}"
    for plugin in plugins:
        result = subprocess.run(["ldd", str(plugin)], capture_output=True, text=True, check=True)
        assert "not found" not in result.stdout, result.stdout

for unit in ["plasma-workspace.target", "plasma-plasmashell.service", "plasma-kwin_wayland.service"]:
    assert (files / ".local/share/systemd/user" / unit).is_file(), unit
assert (files / ".local/share/dbus-1/services/org.kde.krunner.service").is_file()

with Image.open(sys.argv[2]) as image:
    image.verify()
with Image.open(sys.argv[2]) as image:
    image.load()
    print(f"Wallpaper: {image.format}, {image.size}")
subprocess.run(["desktop-file-validate", str(generation / "home-path/share/applications/plasma-manager-commands.desktop")], check=True)
print("Desktop executables, widget metadata, native plugins, user units, D-Bus and wallpaper passed.")
