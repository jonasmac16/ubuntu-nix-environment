"""Exercise the generated Home Manager configuration in a temporary home.

Asserts the Kubuntu rebase's key properties against the built activation
package: the profile contains no Nix KDE application/session/runtime beyond
the one owner-approved Nix-managed extension (Panel Colorizer) and no Kara
plasmoid or QML module at all — Kara is the Kubuntu-native Debian package,
so any Nix copy in the profile is a policy violation while the panel layout
keeps the org.dhruv8sh.kara applet ID. Session variables inject no
Qt/QML/KDE or portal paths, the Plasma session environment script only adds
the extension's QML import path, generated startup scripts invoke only
distro commands, the pinned KConfig writer is idempotent and produces the
intended kwinrc/kwinrulesrc/kglobalshortcutrc/kdeglobals/konsolerc/katerc
settings, and the Bash autostart runner preserves failed-application
retries. No activation, systemd calls, real user files, or live desktop are
involved.
"""
import configparser
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

generation = Path(sys.argv[1])
files = generation / "home-files"
profile = generation / "home-path"
data = files / ".local/share"


def read_ini(path):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read(path)
    return parser


# --- The profile must contain no Nix KDE runtime. ---
for executable in [
    "konsole",
    "kate",
    "dolphin",
    "spectacle",
    "plasmashell",
    "kwin_wayland",
    "startplasma-wayland",
    "start-plasma-workstation",
    "plasma-apply-colorscheme",
    "plasma-apply-desktoptheme",
    "plasma-apply-cursortheme",
    "qdbus",
    "kpackagetool6",
    "systemd-cat",
]:
    assert not (profile / "bin" / executable).exists(), f"Nix profile ships the KDE executable {executable}"
for directory in ["share/kwin", "share/wayland-sessions", "etc/xdg"]:
    assert not (profile / directory).exists(), f"Nix profile ships the KDE directory {directory}"

# The one owner-approved Nix-managed native extension (Panel Colorizer; no
# Kubuntu package exists upstream) is the only sanctioned Nix widget in the
# profile: plasma-manager's panel module installs it automatically. Kara is
# the Kubuntu-native Debian package and must never appear here in any form;
# its exact sets are asserted, so a stale Nix Kara copy fails the check.
# Any other Nix widget in these directories is a policy violation too.
plasmoids = profile / "share/plasma/plasmoids"
assert plasmoids.is_dir(), "the Nix-managed extension plasmoids are missing"
assert sorted(path.name for path in plasmoids.iterdir()) == [
    "luisbocanegra.panel.colorizer",
], sorted(path.name for path in plasmoids.iterdir())
assert not (plasmoids / "org.dhruv8sh.kara").exists(), \
    "the Nix profile ships a Kara plasmoid; Kara is the Kubuntu-native package"
qml_root = profile / "lib/qt-6/qml"
assert qml_root.is_dir(), "the Nix-managed extension QML modules are missing"
# The profile is a symlinked build environment; walk it with symlink
# traversal so the module set is asserted completely.
modules = sorted(
    str(Path(dirpath).relative_to(qml_root))
    for dirpath, _, filenames in os.walk(qml_root, followlinks=True)
    if "qmldir" in filenames
)
assert modules == ["org/kde/plasma/panelcolorizer"], modules
assert not (qml_root / "org/dhruv8sh/kara").exists(), \
    "the Nix profile ships the Kara QML module; Kara is the Kubuntu-native package"
for module in ["org/kde/plasma/panelcolorizer"]:
    assert list((qml_root / module).glob("*.so")), f"the {module} plugin library is missing"
dbus_services = profile / "share/dbus-1/services"
if dbus_services.exists():
    assert not list(dbus_services.glob("org.kde.*")), "Nix profile ships org.kde D-Bus services"
user_units = profile / "share/systemd/user"
if user_units.exists():
    assert not list(user_units.glob("plasma*")), "Nix profile ships Plasma systemd user units"

# The session variables keep only the generic Linux integration that
# independent Nix applications need; no Qt/QML/KDE or portal injection.
session_vars = (profile / "etc/profile.d/hm-session-vars.sh").read_text()
for forbidden in [
    "QT_PLUGIN_PATH",
    "QML_IMPORT_PATH",
    "QML2_IMPORT_PATH",
    "XDG_CURRENT_DESKTOP",
    "XDG_SESSION_DESKTOP",
    "XDG_SESSION_TYPE",
    "QT_QPA_PLATFORM",
    "XDG_MENU_PREFIX",
    "XKB_CONFIG_ROOT",
    "NIX_XDG_DESKTOP_PORTAL_DIR",
    "NIXOS_XDG_DESKTOP_PORTAL_CONFIG_DIR",
    "NIXOS_XDG_OPEN_USE_PORTAL",
]:
    assert forbidden not in session_vars, f"session variables export {forbidden}"
assert 'XDG_DATA_DIRS' in session_vars, "generic Linux XDG_DATA_DIRS integration must stay for Nix applications"

# The Nix-managed extension's session environment goes through Plasma's own
# plasma-workspace/env mechanism (sourced by startplasma), not the global
# session variables, and may only add the profile's QML import path — which
# contains exactly the Panel Colorizer module now; the distro Kara package
# needs no session wiring of any kind.
env_script = files / ".config/plasma-workspace/env/nix-native-extensions.sh"
assert env_script.is_file() and os.access(env_script, os.X_OK), \
    "the plasma-workspace extension environment script must be executable"
env_text = env_script.read_text()
assert '"/home/jonas/.nix-profile/lib/qt-6/qml"' in env_text, env_text
assert "QML_IMPORT_PATH" in env_text and "QML2_IMPORT_PATH" in env_text
for forbidden in [
    "QT_PLUGIN_PATH",
    "XDG_CURRENT_DESKTOP",
    "XDG_SESSION_TYPE",
    "QT_QPA_PLATFORM",
    "XDG_MENU_PREFIX",
    "XKB_CONFIG_ROOT",
    "NIX_XDG_DESKTOP_PORTAL_DIR",
    "dbus-update-activation-environment",
    "export PATH",
    "systemctl",
    "/usr/bin",
]:
    assert forbidden not in env_text, f"the extension environment script must not export {forbidden}"

# --- Portable data-only extension assets. ---
for relative, applet_id in [
    ("plasma/plasmoids/org.kde.windowtitle", "org.kde.windowtitle"),
    ("plasma/plasmoids/plasmusic-toolbar", "plasmusic-toolbar"),
]:
    root = data / relative
    metadata = json.loads((root / "metadata.json").read_text())
    assert metadata["KPlugin"]["Id"] == applet_id, (relative, metadata["KPlugin"]["Id"])
    assert metadata["X-Plasma-API-Minimum-Version"].startswith("6."), (relative, metadata)
    assert (root / "contents/ui/main.qml").is_file(), relative
kwin_script = data / "kwin/scripts/krohnkite"
metadata = json.loads((kwin_script / "metadata.json").read_text())
assert metadata["KPlugin"]["Id"] == "krohnkite"
assert metadata["X-Plasma-API"] == "declarativescript"
assert (kwin_script / "contents/code/script.js").is_file()
assert not list(kwin_script.glob("**/*.so")), "the KWin script must not ship native plugins"
assert (data / "color-schemes/Dracula.colors").is_file()
assert (data / "konsole/Dracula.colorscheme").is_file()
assert (data / "konsole/Workstation.profile").is_file()

# The qdbus wrapper targets the distro Qt6 tool.
qdbus = files / ".local/bin/qdbus"
assert qdbus.is_file() and os.access(qdbus, os.X_OK), "qdbus wrapper must be executable"
assert "exec /usr/bin/qdbus6" in qdbus.read_text()

# The autostart entry runs the runner from the user data directory.
autostart = files / ".config/autostart/plasma-manager-autostart.desktop"
assert "Exec=/home/jonas/.local/share/plasma-manager/run_all.sh" in autostart.read_text()

# --- Generated startup scripts reference only distro commands. ---
run_all = (data / "plasma-manager/run_all.sh").read_text()
assert run_all.splitlines()[0].startswith("#!/nix/store/") and run_all.splitlines()[0].endswith("/bin/bash"), \
    "run_all.sh must run under pinned Bash for the generated ERR-trap children"
assert 'export PATH="/home/jonas/.local/bin:/usr/bin:$PATH"' in run_all, \
    "run_all.sh must expose the qdbus wrapper directory to the generated scripts"
assert "/usr/bin/systemctl --user restart" in run_all
# The only permitted Nix store references are the pinned Bash interpreter
# (shebang and the child invocations); no other Nix executable may appear.
bash_path = run_all.splitlines()[0][len("#!"):]
for line in run_all.splitlines():
    for occurrence in re.findall(r"/nix/store/\S+", line):
        assert occurrence == bash_path, f"run_all.sh references the Nix executable {occurrence}"

scripts = sorted((data / "plasma-manager/scripts").glob("*.sh"))
assert scripts, "plasma-manager startup scripts are missing"
for script in scripts:
    text = script.read_text()
    assert "/nix/store" not in text, f"{script.name} references a Nix store path"
apply_themes = (data / "plasma-manager/scripts/1_script_apply_themes.sh").read_text()
assert "plasma-apply-desktoptheme breeze-dark" in apply_themes
assert "plasma-apply-cursortheme Breeze_Light" in apply_themes
assert "plasma-apply-colorscheme Dracula" in apply_themes
apply_icons = (data / "plasma-manager/scripts/1_script_apply-icons.sh").read_text()
assert "/usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons breeze-dark" in apply_icons
assert "plasma-changeicons" not in apply_themes, "the icon theme must not apply through a Nix store path"
panels = (data / "plasma-manager/scripts/2_desktop_script_panels.sh").read_text()
assert "qdbus org.kde.plasmashell" in panels

# The panel layout keeps every intended applet, including the Kara applet
# ID: Kara is the Kubuntu-native Debian package now, so the ID stays in the
# generated layout while the plugin itself comes from the distro .deb
# (docs/kubuntu-migration.md).
panels_js = (data / "plasma-manager/data/desktop_script_panels.js").read_text()
for applet in [
    "org.kde.plasma.kickoff",
    "org.dhruv8sh.kara",
    "org.kde.windowtitle",
    "org.kde.plasma.panelspacer",
    "plasmusic-toolbar",
    "org.kde.plasma.systemtray",
    "org.kde.plasma.digitalclock",
    "luisbocanegra.panel.colorizer",
]:
    assert applet in panels_js, f"panel script lost the {applet} applet"

# The hotkey commands keep their shortcuts without a Nix systemd wrapper.
commands_entry = (profile / "share/applications/plasma-manager-commands.desktop").read_text()
assert "Exec=/usr/bin/konsole" in commands_entry, "the Konsole hotkey must launch the Kubuntu binary"
assert "Exec=/nix/store/" in commands_entry and "wofi --show drun" in commands_entry
assert "systemd-cat" not in commands_entry

with tempfile.TemporaryDirectory() as temp:
    home = Path(temp)
    env = os.environ | {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                        "XDG_DATA_HOME": str(home / ".local/share"), "XDG_DATA_DIRS": "/sentinel/share"}
    for key in ["__HM_SESS_VARS_SOURCED", "__NIX_PROFILES_SOURCED", "TERM"]:
        env.pop(key, None)

    # Run the actual pinned plasma-manager KConfig writer twice, redirecting
    # its absolute destination paths into the test home. This is coupled to
    # the pinned plasma-manager's activation shape: `configure-plasma` runs
    # `$DRY_RUN_CMD /nix/store/…-plasma-config`, whose content is
    # `write_config <data.json> <resetFiles> <immutableFlag>`; command[1]
    # is the settings JSON and the remaining arguments carry the reset list.
    # A plasma-manager bump may change this shape and must update this test.
    activation = (generation / "activate").read_text()
    match = re.search(r"\$DRY_RUN_CMD (/nix/store/[^\s]+-plasma-config)", activation)
    assert match, "Missing Plasma activation command"
    command = shlex.split(Path(match[1]).read_text())
    settings = json.loads(Path(command[1]).read_text())
    def relocated(path):
        return str(home / Path(path).relative_to("/home/jonas"))
    settings = {relocated(path): value for path, value in settings.items()}
    assert str(home / ".config/kwinrc") in settings, "kwinrc is not written by the KConfig writer"
    assert str(home / ".config/kwinrulesrc") in settings
    assert str(home / ".config/kglobalshortcutsrc") in settings
    assert str(home / ".config/kdeglobals") in settings
    assert str(home / ".config/konsolerc") in settings
    assert str(home / ".config/katerc") in settings
    blob = home / "settings.json"
    blob.write_text(json.dumps(settings))
    command[1] = str(blob)
    command[2:] = [arg.replace("/home/jonas/", str(home) + "/") for arg in command[2:]]
    (home / ".config").mkdir(exist_ok=True)
    (home / ".config/kdeglobals").write_text("[UserPreference]\nKeepMe=true\n")
    subprocess.run(command, env=env, check=True)
    before = {p: Path(p).read_bytes() for p in settings if Path(p).exists()}
    subprocess.run(command, env=env, check=True)
    assert before == {p: Path(p).read_bytes() for p in before}, "KConfig writer is not idempotent"
    assert read_ini(home / ".config/kdeglobals")["UserPreference"]["KeepMe"] == "true"

    kwin = read_ini(home / ".config/kwinrc")
    assert kwin["Plugins"]["krohnkiteEnabled"] == "true"
    assert kwin["Script-krohnkite"]["floatingClass"] == "wofi"
    assert kwin["Desktops"]["Number"] == "4"
    assert kwin["Windows"]["SeparateScreenFocus"] == "true"
    assert kwin["Windows"]["ActiveMouseScreen"] == "false"

    rule = read_ini(home / ".config/kwinrulesrc")["1"]
    assert rule["wmclass"] == "wofi" and rule["wmclassmatch"] == "2" and rule["wmclasscomplete"] == "true"
    # KWin 6.6 PlacementCentered (src/options.h) and force (rules.h).
    assert rule["placement"] == "5" and rule["placementrule"] == "2"
    assert rule["above"] == "true" and rule["aboverule"] == "2"
    assert rule["noborder"] == "true" and rule["noborderrule"] == "2"

    shortcuts = read_ini(home / ".config/kglobalshortcutsrc")
    assert shortcuts["plasma-manager-commands.desktop"]["launch-wofi"].startswith("Meta+Space,")
    assert shortcuts["plasma-manager-commands.desktop"]["launch-konsole"].startswith("Meta+Shift+Return,")
    assert shortcuts["org.kde.krunner.desktop"]["_launch"] == "Alt+F2,,"
    for key, binding in [
        ("KrohnkiteFocusRight", "Meta+Alt+L,,"),
        ("KrohnkiteFocusLeft", "Meta+Alt+H,,"),
        ("KrohnkiteDecrease", "Meta+Alt+D,,"),
        ("KrohnkiteTileLayout", "Meta+Alt+T,,"),
        ("KrohnkiteMonocleLayout", "Meta+Alt+M,,"),
        ("KrohnkiteRotate", "Meta+Alt+R,,"),
        ("KrohnkiteRotatePart", "Meta+Alt+Shift+R,,"),
    ]:
        assert shortcuts["kwin"][key] == binding, key

    assert read_ini(home / ".config/kdeglobals")["Icons"]["Theme"] == "breeze-dark"
    assert read_ini(home / ".config/konsolerc")["Desktop Entry"]["DefaultProfile"] == "Workstation.profile"
    katerc = read_ini(home / ".config/katerc")
    assert katerc["KTextEditor Renderer"]["Text Font"].startswith("Noto Sans Mono,")
    assert katerc["KTextEditor Renderer"]["Color Theme"] == "Dracula"
    assert katerc["KTextEditor Renderer"]["Auto Color Theme Selection"] == "false"

    # The real autostart runner must use Bash for generated /bin/sh children.
    # ERR is deliberately triggered: a failed application must not be stamped
    # successful, and a successful script must not run again on the next login.
    manager = home / ".local/share/plasma-manager"
    scripts_dir = manager / "scripts"
    scripts_dir.mkdir(parents=True)
    child = scripts_dir / "0_fixture.sh"
    child.write_text('''#!/bin/sh
if [ ! -f "$HOME/success" ]; then
  success=1
  trap 'success=0' ERR
  if [ ! -f "$HOME/allow-success" ]; then false; fi
  if [ "$success" -eq 1 ]; then
    printf 'applied\\n' >> "$HOME/applied"
    touch "$HOME/success"
  fi
fi
''')
    child.chmod(0o755)
    runner = manager / "run_all.sh"
    runner.write_text((data / "plasma-manager/run_all.sh").read_text().replace("/home/jonas/", str(home) + "/"))
    runner.chmod(0o755)
    subprocess.run([str(runner)], env=env, check=True)
    assert not (home / "success").exists(), "Failed script incorrectly stamped successful"
    (home / "allow-success").touch()
    subprocess.run([str(runner)], env=env, check=True)
    subprocess.run([str(runner)], env=env, check=True)
    assert (home / "applied").read_text() == "applied\n"

print("No-Nix-KDE profile, distro-only startup scripts, extension assets, "
      "generated KConfig idempotence and Bash autostart semantics passed.")
