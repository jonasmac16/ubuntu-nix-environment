"""Exercise the generated Home Manager configuration in a temporary home.

Asserts the Kubuntu rebase's key properties against the built activation
package: the profile contains no Nix KDE application/session/runtime beyond
the one owner-approved Nix-managed native extension (Panel Colorizer),
session variables inject no Qt/QML/KDE or portal paths, the Plasma session
environment script only adds the extension's QML import path, generated
startup scripts invoke only distro commands, the Bitwarden agent environment is session-scoped, Vicinae and its
Bitwarden extension are installed declaratively, the pinned KConfig writer is idempotent and produces the intended
kwinrc/kwinrulesrc/kglobalshortcutrc/kdeglobals/konsolerc/katerc settings,
and the Bash autostart runner preserves failed-application retries. No
activation, systemd calls, real user files, or live desktop are involved.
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
import xml.etree.ElementTree as ET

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

# Panel Colorizer is the one owner-approved Nix-managed native extension
# (no Kubuntu package exists upstream) and therefore the only sanctioned
# Nix widget in the profile: plasma-manager's panel module installs it
# automatically. Its plasmoid and compiled QML module are asserted exactly;
# any other Nix widget in these directories is a policy violation. The exact
# sets also reject stale Nix Kara artifacts from earlier generations.
plasmoids = profile / "share/plasma/plasmoids"
assert plasmoids.is_dir(), "the Nix-managed extension plasmoids are missing"
assert sorted(path.name for path in plasmoids.iterdir()) == [
    "luisbocanegra.panel.colorizer",
], sorted(path.name for path in plasmoids.iterdir())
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
for module in ["org/kde/plasma/panelcolorizer"]:
    assert list((qml_root / module).glob("*.so")), f"the {module} plugin library is missing"
# The retired Kara applet must not survive in the profile in any form.
for stale in ["org.dhruv8sh.kara", "kara"]:
    assert not (profile / "share/plasma/plasmoids" / stale).exists(), \
        f"the stale Nix Kara artifact {stale} is still in the profile"
    assert not (qml_root / stale).exists(), \
        f"the stale Nix Kara QML module {stale} is still in the profile"
dbus_services = profile / "share/dbus-1/services"
if dbus_services.exists():
    assert not list(dbus_services.glob("org.kde.*")), "Nix profile ships org.kde D-Bus services"
user_units = profile / "share/systemd/user"
if user_units.exists():
    assert not list(user_units.glob("plasma*")), "Nix profile ships Plasma systemd user units"

assert (profile / "bin/rbw").is_file(), "rbw must be installed in the desktop profile"
assert (profile / "bin/vicinae").is_file(), "Vicinae must be installed in the desktop profile"
extension_root = data / "vicinae/extensions"
assert extension_root.is_dir(), "the Vicinae extension directory is missing"
bitwarden_extensions = [p for p in extension_root.iterdir() if "bitwarden" in p.name]
assert len(bitwarden_extensions) == 1, bitwarden_extensions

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
assert "SSH_AUTH_SOCK" in session_vars
assert "/home/jonas/.bitwarden-ssh-agent.sock" in session_vars

# SSH agent environment is user-session data, not a KDE runtime injection.
agent_envd = files / ".config/environment.d/10-bitwarden-ssh-agent.conf"
assert agent_envd.is_file()
assert agent_envd.read_text() == "SSH_AUTH_SOCK=/home/jonas/.bitwarden-ssh-agent.sock\n"
agent_env = files / ".config/plasma-workspace/env/bitwarden-ssh-agent.sh"
assert agent_env.is_file() and os.access(agent_env, os.X_OK)
agent_env_text = agent_env.read_text()
assert 'export SSH_AUTH_SOCK="/home/jonas/.bitwarden-ssh-agent.sock"' in agent_env_text
assert "dbus-update-activation-environment --systemd SSH_AUTH_SOCK" in agent_env_text
assert "systemctl --user import-environment SSH_AUTH_SOCK" in agent_env_text
for forbidden in ["QT_PLUGIN_PATH", "QML_IMPORT_PATH", "QML2_IMPORT_PATH", "LD_LIBRARY_PATH", "export PATH"]:
    assert forbidden not in agent_env_text, f"Bitwarden environment script exports {forbidden}"


# The Nix-managed extensions' session environment goes through Plasma's own
# plasma-workspace/env mechanism (sourced by startplasma), not the global
# session variables, and may only add the profile's QML import path.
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
    ("plasma/plasmoids/com.n3thshan.nokara", "com.n3thshan.nokara"),
]:
    root = data / relative
    metadata = json.loads((root / "metadata.json").read_text())
    assert metadata["KPlugin"]["Id"] == applet_id, (relative, metadata["KPlugin"]["Id"])
    assert metadata["X-Plasma-API-Minimum-Version"].startswith("6."), (relative, metadata)
    assert (root / "contents/ui/main.qml").is_file(), relative

# Nokara is the pinned, data-only replacement for the retired Kara applet:
# its applet ID and Plasma 6 API declaration are exact, its configuration
# schema is parseable, and it must ship no native library at all.
nokara = data / "plasma/plasmoids/com.n3thshan.nokara"
nokara_metadata = json.loads((nokara / "metadata.json").read_text())
assert nokara_metadata["KPlugin"]["Id"] == "com.n3thshan.nokara", nokara_metadata
assert nokara_metadata["X-Plasma-API-Minimum-Version"] == "6.6", nokara_metadata
assert nokara_metadata["KPackageStructure"] == "Plasma/Applet", nokara_metadata
assert "ServiceTypes" not in nokara_metadata["KPlugin"], nokara_metadata
nokara_config = ET.parse(nokara / "contents/config/main.xml").getroot()
# The kcfg schema declares a default namespace; strip it so the entry
# names can be matched directly.
nokara_entries = {
    entry.get("name"): entry.findtext("default")
    for entry in nokara_config.iter()
    if entry.tag.rsplit("}", 1)[-1] == "entry"
}
for key in [
    "middleButtonCommand",
    "desktopWrapOn",
    "singleRow",
    "showAddDesktop",
    "hideSingleWorkspace",
    "indicatorType",
    "activeText",
    "inactiveText",
    "activeTextYOffset",
    "dotSizeCustom",
    "spacingHorizontal",
    "spacingVertical",
    "boldOnActive",
    "italicOnActive",
    "highlightOnActive",
]:
    assert key in nokara_entries, f"Nokara's configuration schema lacks {key}"
assert not list(nokara.resolve().glob("**/*.so")), "the Nokara applet must not ship native plugins"
kwin_script = data / "kwin/scripts/krohnkite"
metadata = json.loads((kwin_script / "metadata.json").read_text())
assert metadata["KPlugin"]["Id"] == "krohnkite"
assert metadata["X-Plasma-API"] == "declarativescript"
assert (kwin_script / "contents/code/script.js").is_file()
assert not list(kwin_script.glob("**/*.so")), "the KWin script must not ship native plugins"
# The current desktop theme is Catppuccin, not the retired Dracula setup.
color_scheme_assets = list((data / "color-schemes").glob("Catppuccin*Peach.colors"))
assert len(color_scheme_assets) == 1, color_scheme_assets
konsole_scheme_assets = list((data / "konsole").glob("catppuccin-*.colorscheme"))
assert len(konsole_scheme_assets) == 1, konsole_scheme_assets
flavor = konsole_scheme_assets[0].stem.removeprefix("catppuccin-")
assert color_scheme_assets[0].stem == f"Catppuccin{flavor.title()}Peach", color_scheme_assets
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
assert f"plasma-apply-cursortheme catppuccin-{flavor}-peach-cursors" in apply_themes
assert f"plasma-apply-colorscheme Catppuccin{flavor.title()}Peach" in apply_themes
apply_icons = (data / "plasma-manager/scripts/2_script_apply-icons.sh").read_text()
icon_theme = "Papirus-Light" if flavor == "latte" else "Papirus-Dark"
assert f"/usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons {icon_theme}" in apply_icons
assert "plasma-changeicons" not in apply_themes, "the icon theme must not apply through a Nix store path"
panels = (data / "plasma-manager/scripts/2_desktop_script_panels.sh").read_text()
assert "qdbus org.kde.plasmashell" in panels

# The panel layout keeps every intended applet, including the Nix-managed
# native extension (docs/kubuntu-migration.md).
panels_js = (data / "plasma-manager/data/desktop_script_panels.js").read_text()
for applet in [
    "org.kde.plasma.kickoff",
    "com.n3thshan.nokara",
    "org.kde.windowtitle",
    "org.kde.plasma.panelspacer",
    "plasmusic-toolbar",
    "org.kde.plasma.systemtray",
    "org.kde.plasma.digitalclock",
    "luisbocanegra.panel.colorizer",
]:
    assert applet in panels_js, f"panel script lost the {applet} applet"
# The retired Kara applet must not reappear in the panel.
assert "org.dhruv8sh.kara" not in panels_js, "the retired Kara applet is still in the panel"

# Nokara replaces Kara in the same left-side position: immediately after
# Kickoff and before Window Title.
applet_order = [
    match.group(1)
    for match in re.finditer(r'panelWidgets\["([^"]+)"\] = panel\.addWidget', panels_js)
]
assert "com.n3thshan.nokara" in applet_order, applet_order
nokara_index = applet_order.index("com.n3thshan.nokara")
kickoff_index = applet_order.index("org.kde.plasma.kickoff")
windowtitle_index = applet_order.index("org.kde.windowtitle")
assert kickoff_index < nokara_index < windowtitle_index, applet_order

# The declarative Nokara appearance and behaviour must reach the generated
# panel script, so a missing or misgrouped configuration cannot pass.
nokara_block = panels_js.split('panelWidgets["com.n3thshan.nokara"]', 1)[1]
nokara_block = nokara_block.split('panelWidgets["org.kde.windowtitle"]', 1)[0]
assert 'w.currentConfigGroup = ["General"];' in nokara_block, nokara_block
for key, value in [
    ("desktopWrapOn", "true"),
    ("singleRow", "true"),
    ("showAddDesktop", "false"),
    ("hideSingleWorkspace", "false"),
    ("indicatorType", "0"),
    ("activeText", '"●"'),
    ("inactiveText", '"○"'),
    ("activeTextYOffset", "0"),
    ("dotSizeCustom", "12"),
    ("spacingHorizontal", "4"),
    ("spacingVertical", "4"),
    ("boldOnActive", "false"),
    ("italicOnActive", "false"),
    ("highlightOnActive", "false"),
    ("middleButtonCommand", '"Grid View"'),
]:
    assert f'w.writeConfig("{key}", {value});' in nokara_block, \
        f"the Nokara configuration is missing {key}={value}"

# The hotkey commands keep their shortcuts without a Nix systemd wrapper.
commands_entry = (profile / "share/applications/plasma-manager-commands.desktop").read_text()
assert "Exec=/usr/bin/alacritty" in commands_entry
assert "wofi --show drun" not in commands_entry
assert "Exec=/usr/bin/krunner --runner baloosearch" in commands_entry
assert "systemd-cat" not in commands_entry
assert "Exec=/home/jonas/.nix-profile/bin/vicinae cmd launch @bl4zee1g/" in commands_entry
assert ":browse-vault" in commands_entry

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
    assert kwin["Windows"]["SeparateScreenFocus"] == "true"
    assert kwin["Windows"]["ActiveMouseScreen"] == "false"

    rule = read_ini(home / ".config/kwinrulesrc")["1"]
    assert rule["wmclass"] == "wofi" and rule["wmclassmatch"] == "2" and rule["wmclasscomplete"] == "true"
    # KWin 6.6 PlacementCentered (src/options.h) and force (rules.h).
    assert rule["placement"] == "5" and rule["placementrule"] == "2"
    assert rule["above"] == "true" and rule["aboverule"] == "2"
    assert rule["noborder"] == "true" and rule["noborderrule"] == "2"

    shortcuts = read_ini(home / ".config/kglobalshortcutsrc")
    assert shortcuts["plasma-manager-commands.desktop"]["launch-wofi"] == "none,,"
    assert shortcuts["plasma-manager-commands.desktop"]["launch-bitwarden"].startswith("Meta+P,")
    assert "Meta+P" not in shortcuts["kded5"].get("display", "")
    assert shortcuts["kwin"]["Toggle Last Used Desktop"] == "Meta+Z,,"
    assert kwin["Plugins"]["move-windows-to-desktopsEnabled"] == "true"
    assert kwin["Desktops"]["Number"] == "6"
    for n, name in enumerate(["Web", "Research", "Writing", "Development", "Comms", "Utilities"], 1):
        assert kwin["Desktops"][f"Name_{n}"] == name
        assert kwin["Desktops"][f"Id_{n}"] == f"Desktop_{n}"
    rules = read_ini(home / ".config/kwinrulesrc")
    for app, target in [("firefox", 1), ("zotero", 2), ("kate", 4), ("konsole", 4)]:
        matches = [rules[s] for s in rules.sections() if rules[s].get("Description", "").endswith(f" / {app}")]
        assert len(matches) == 1, app
        assert matches[0]["desktops"] == f"Desktop_{target}", app
        assert matches[0]["desktopsrule"] == "3" and matches[0]["types"] == "1", app
    script = files / ".local/share/kwin/scripts/move-windows-to-desktops"
    assert json.loads((script / "metadata.json").read_text())["KPlugin"]["Id"] == "move-windows-to-desktops"
    assert (script / "contents/code/main.js").is_file()
    for n in range(1, 11):
        key = str(n % 10)
        assert shortcuts["kwin"][f"Switch to Desktop {n}"] == "none,,"
        assert shortcuts["kwin"][f"Switch to Desktop {n} (AutoBackAndForth)"].startswith(f"Meta+{key}," if n <= int(kwin["Desktops"]["Number"]) else "none,,")
        for action, modifier in [
                                 ("Window to Desktop", "Meta+Ctrl"),
                                 ("Move with Window to Desktop", "Meta+Shift")]:
            binding = shortcuts["kwin"][f"{action} {n}"]
            if n <= 6:
                assert binding.startswith(f"{modifier}+{key},")
            else:
                assert binding == "none,,", binding
    assert shortcuts["plasma-manager-commands.desktop"]["launch-konsole"].startswith("Meta+Return,")
    assert shortcuts["org.kde.krunner.desktop"]["_launch"] == "none,,"
    for key, binding in [
        ("KrohnkiteFocusRight", "Meta+Right,,"),
        ("KrohnkiteFocusLeft", "Meta+Left,,"),
        ("KrohnkiteDecrease", "Meta+Ctrl+D,,"),
        ("KrohnkiteTileLayout", "Meta+Alt+2,,"),
        ("KrohnkiteMonocleLayout", "Meta+Alt+4,,"),
        ("KrohnkiteRotate", "Meta+Alt+R,,"),
        ("KrohnkiteRotatePart", "Meta+Alt+Shift+R,,"),
    ]:
        assert shortcuts["kwin"][key] == binding, key

    assert read_ini(home / ".config/kdeglobals")["Icons"]["Theme"] == icon_theme
    assert read_ini(home / ".config/konsolerc")["Desktop Entry"]["DefaultProfile"] == "Workstation.profile"
    katerc = read_ini(home / ".config/katerc")
    assert katerc["KTextEditor Renderer"]["Text Font"].startswith("FiraCode Nerd Font Mono,")
    assert katerc["KTextEditor Renderer"]["Color Theme"] == f"Catppuccin {flavor.title()}"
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
