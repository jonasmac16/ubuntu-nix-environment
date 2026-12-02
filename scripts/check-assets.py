"""Validate built asset and extension manifests without activating a profile.

Checks the extension metadata of the linked user data and the single
Nix-managed native extension (Panel Colorizer), rejects any Kara plasmoid or
QML module from the Nix profile (Kara is the Kubuntu-native Debian
package), verifies the native plugin's shared-library linkage, the
wallpaper's complete decoding, and the hotkey command desktop entry.
Runtime behaviour of every widget in a real Kubuntu Plasma session is a
separate, documented hardware/VM gate (docs/kubuntu-migration.md); this
script verifies the built artifacts only.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

from PIL import Image

generation = Path(sys.argv[1])
files = generation / "home-files"
profile = generation / "home-path"
data = files / ".local/share"

# The Nix-managed native extension: no Kubuntu package exists upstream, so
# the repository owner installs Panel Colorizer from Nix by explicit
# decision. The profile carries its applet and compiled QML module; loading
# it in the distro Plasma 6.6 shell is the documented live gate. Kara is the
# Kubuntu-native Debian package and must never appear in the profile.
for relative, applet_id in [
    ("share/plasma/plasmoids/luisbocanegra.panel.colorizer", "luisbocanegra.panel.colorizer"),
]:
    root = profile / relative
    metadata = json.loads((root / "metadata.json").read_text())
    assert metadata["KPlugin"]["Id"] == applet_id, (relative, metadata["KPlugin"]["Id"])
    assert metadata["X-Plasma-API-Minimum-Version"].startswith("6."), (relative, metadata)
    assert (root / "contents/ui/main.qml").is_file(), relative
assert not (profile / "share/plasma/plasmoids/org.dhruv8sh.kara").exists(), \
    "the Nix profile ships a Kara plasmoid; Kara is the Kubuntu-native package"
assert not (profile / "lib/qt-6/qml/org/dhruv8sh/kara").exists(), \
    "the Nix profile ships the Kara QML module; Kara is the Kubuntu-native package"

# The compiled QML module must be present and its shared-library
# dependencies must resolve inside the build environment. Distros symbol
# compatibility with the Kubuntu Qt/Plasma is part of the live gate, not a
# build-time property.
for module, library in [
    ("lib/qt-6/qml/org/kde/plasma/panelcolorizer", "libpanelcolorizerplugin.so"),
]:
    plugin = profile / module / library
    assert plugin.is_file(), (module, library)
    result = subprocess.run(["ldd", str(plugin)], capture_output=True, text=True, check=True)
    assert "not found" not in result.stdout, result.stdout

# Data-only extension manifests: exact applet/script IDs, Plasma 6 API
# declarations and a parseable configuration schema where the upstream ships
# one. Native code in these assets is rejected outright: they must stay
# portable user data.
for relative, applet_id in [
    ("plasma/plasmoids/org.kde.windowtitle", "org.kde.windowtitle"),
    ("plasma/plasmoids/plasmusic-toolbar", "plasmusic-toolbar"),
]:
    root = data / relative
    metadata = json.loads((root / "metadata.json").read_text())
    assert metadata["KPlugin"]["Id"] == applet_id, (relative, metadata["KPlugin"]["Id"])
    assert metadata["X-Plasma-API-Minimum-Version"].startswith("6."), (relative, metadata)
    assert (root / "contents/ui/main.qml").is_file(), relative
    config = root / "contents/config/main.xml"
    if config.is_file():
        ET.parse(config)

kwin_script = data / "kwin/scripts/krohnkite"
metadata = json.loads((kwin_script / "metadata.json").read_text())
assert metadata["KPlugin"]["Id"] == "krohnkite"
assert metadata["X-Plasma-API"] == "declarativescript"
assert metadata["X-Plasma-API-Minimum-Version"].startswith("6."), metadata
assert (kwin_script / "contents/code/script.js").is_file()
assert (kwin_script / "contents/ui/main.qml").is_file()
# The data-only assets must not ship native plugins: distro Plasma must
# never load a Nix-built .so through them. The store links are resolved
# first so the search is not a vacuous pass over symlinked directories.
for relative in [
    "plasma/plasmoids/org.kde.windowtitle",
    "plasma/plasmoids/plasmusic-toolbar",
    "kwin/scripts/krohnkite",
]:
    resolved = (data / relative).resolve()
    assert resolved.is_dir(), relative
    assert not list(resolved.glob("**/*.so")), f"{relative} must not ship native plugins"

# Theme assets: the Dracula KDE color scheme and the Konsole color scheme.
dracula = (data / "color-schemes/Dracula.colors").read_text()
assert "[General]" in dracula and "Dracula" in dracula
konsole_scheme = (data / "konsole/Dracula.colorscheme").read_text()
assert "Background" in konsole_scheme
profile_ini = (data / "konsole/Workstation.profile").read_text()
assert "Name=Workstation" in profile_ini and "ColorScheme=Dracula" in profile_ini

# The qdbus wrapper and the autostart runner must be executable user files.
for executable in [files / ".local/bin/qdbus", data / "plasma-manager/run_all.sh"]:
    assert executable.is_file() and os.access(executable, os.X_OK), executable

# The hotkey desktop entry must be valid and reference only the intended
# launchers: the distro Konsole and the pinned Nix Wofi.
entry = profile / "share/applications/plasma-manager-commands.desktop"
subprocess.run(["desktop-file-validate", str(entry)], check=True)
text = entry.read_text()
assert "Exec=/usr/bin/konsole" in text
assert "wofi --show drun" in text and "Exec=/nix/store/" in text
assert "systemd-cat" not in text

with Image.open(sys.argv[2]) as image:
    image.verify()
with Image.open(sys.argv[2]) as image:
    image.load()
    print(f"Wallpaper: {image.format}, {image.size}")
print("Extension manifests, Kara exclusion, native-plugin linkage, theme "
      "assets, executables and the hotkey desktop entry passed.")
