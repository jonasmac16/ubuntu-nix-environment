"""Load the requested widgets with plasmoidviewer on an isolated Xvfb server.

This checks QML/native plugin loading, not KWin, SDDM or panel layout. Plasma
6.8's nested KWin requires a render device/DRI3 unavailable in the build sandbox.
"""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

generation = Path(sys.argv[1])
desktop = (generation / "home-files/.local/share/workstation/desktop").resolve()
if "--inside" not in sys.argv:
    with tempfile.TemporaryDirectory(prefix="plasma-smoke-") as temp:
        root = Path(temp)
        env = os.environ.copy()
        for key in ["DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS", "SESSION_MANAGER"]:
            env.pop(key, None)
        for key, suffix in {"HOME": "home", "XDG_RUNTIME_DIR": "run", "XDG_CONFIG_HOME": "config",
                            "XDG_DATA_HOME": "data", "XDG_CACHE_HOME": "cache"}.items():
            path = root / suffix
            path.mkdir(mode=0o700)
            env[key] = str(path)
        env.update({
            "XDG_DATA_DIRS": f"{desktop}/share:{generation}/home-path/share",
            "XDG_CONFIG_DIRS": f"{desktop}/etc/xdg",
            "QT_PLUGIN_PATH": f"{desktop}/lib/qt-6/plugins",
            "QML2_IMPORT_PATH": f"{desktop}/lib/qt-6/qml",
            "QML_IMPORT_PATH": f"{desktop}/lib/qt-6/qml",
            "XDG_CURRENT_DESKTOP": "KDE", "XDG_SESSION_TYPE": "x11",
            "QT_QPA_PLATFORM": "xcb", "GDK_BACKEND": "x11",
            "QT_FORCE_STDERR_LOGGING": "1", "QT_QUICK_BACKEND": "software",
            "QT_XCB_GL_INTEGRATION": "none",
            "DBUS_SYSTEM_BUS_ADDRESS": "unix:path=/nonexistent",
            "PATH": f"{desktop}/bin:{generation}/home-path/bin:" + env["PATH"],
        })
        process = subprocess.Popen(["xvfb-run", "-a", "dbus-run-session", "--config-file=" + os.environ["SMOKE_DBUS_CONFIG"],
                                    "--", sys.executable, __file__, str(generation), "--inside"], env=env, start_new_session=True)
        try:
            result = process.wait(timeout=90)
        finally:
            # D-Bus-activated helpers may still be flushing font caches after
            # the bus exits. Stop the isolated process group before cleanup.
            try:
                os.killpg(process.pid, signal.SIGTERM)
                time.sleep(1)
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        sys.exit(result)

widgets = ["org.dhruv8sh.kara", "org.kde.windowtitle", "plasmusic-toolbar", "luisbocanegra.panel.colorizer"]
commands = [["plasmoidviewer", "--containment", "org.kde.panel", "--applet", widget, "--formfactor", "horizontal"] for widget in widgets]
commands.append(["wofi", "--show", "drun", "--normal-window"])
for index, command in enumerate(commands):
    logfile = Path(os.environ["XDG_CACHE_HOME"]) / f"widget-{index}.log"
    with logfile.open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=log, start_new_session=True)
        try:
            time.sleep(5)
            messages = logfile.read_text(errors="replace")
            assert process.poll() is None, messages
            for marker in ["Error loading QML file", "is not installed", "is not a type", "TypeError:", "ReferenceError:"]:
                assert marker not in messages, messages
            print(f"Loaded: {' '.join(command)}")
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
print("Widget loading and Wofi X11 normal-window startup passed; Wayland/login remain hardware checks.")
