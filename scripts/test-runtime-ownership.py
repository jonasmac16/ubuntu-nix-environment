"""Regression checks for the build-time desktop ownership policy."""
from pathlib import Path
import subprocess
import tempfile

checker = Path(__file__).resolve().parent / "check-runtime-ownership"
repo = checker.parent.parent
extensions = (repo / "home/desktop/extensions.nix").read_text()
assert '.KPackageStructure = "Plasma/Applet"' in extensions
assert '.KPlugin |= del(.ServiceTypes)' in extensions
assert "com.n3thshan.nokara" in extensions

with tempfile.TemporaryDirectory() as temp:
    profile = Path(temp)

    def check(*args):
        return subprocess.run(
            ["bash", str(checker), *map(str, args)],
            capture_output=True, text=True, check=False,
        ).returncode

    assert check() == 2
    assert check(profile / "missing") == 1
    assert check(profile) == 0
    for relative in (
        "bin/plasmashell",
        "share/wayland-sessions/plasma.desktop",
        "share/dbus-1/services/org.kde.test.service",
        "share/systemd/user/plasma-test.service",
        "share/plasma/plasmoids/unexpected/metadata.json",
        "lib/qt-6/qml/Unexpected/qmldir",
    ):
        asset = profile / relative
        asset.parent.mkdir(parents=True, exist_ok=True)
        asset.touch()
        assert check(profile) == 1, relative
        asset.unlink()
        parent = asset.parent
        while parent != profile and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent

    for relative in (
        "share/plasma/plasmoids/luisbocanegra.panel.colorizer/metadata.json",
        "lib/qt-6/qml/org/kde/plasma/panelcolorizer/qmldir",
    ):
        asset = profile / relative
        asset.parent.mkdir(parents=True, exist_ok=True)
        asset.touch()
    assert check(profile) == 0

    session = profile / "etc/profile.d/hm-session-vars.sh"
    session.parent.mkdir(parents=True)
    session.write_text("export QML_IMPORT_PATH=/unexpected\n")
    assert check(profile) == 1
    for variable in (
        "LD_LIBRARY_PATH", "LIBGL_DRIVERS_PATH", "LIBVA_DRIVERS_PATH",
        "LIBVA_DRIVER_NAME", "GBM_BACKENDS_PATH", "__EGL_VENDOR_LIBRARY_FILENAMES",
        "VK_ICD_FILENAMES", "VK_DRIVER_FILES", "VK_LAYER_PATH", "DRI_PRIME",
        "MESA_LOADER_DRIVER_OVERRIDE", "__NV_PRIME_RENDER_OFFLOAD",
        "__GLX_VENDOR_LIBRARY_NAME",
    ):
        session.write_text(f"export {variable}=/unexpected\n")
        assert check(profile) == 1, variable
    session.write_text("export EDITOR=kate\n")
    assert check(profile) == 0

print("Desktop runtime ownership regression checks passed.")
