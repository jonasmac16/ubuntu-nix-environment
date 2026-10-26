"""Exercise generated Home Manager config and startup code in a temporary home.

No activation, systemd calls, real user files, or live desktop are involved.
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
desktop = (files / ".local/share/workstation/desktop").resolve()


def read_ini(path):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read(path)
    return parser


# All external commands used by the generated plasma-manager scripts must be
# in the installed profile, not merely in a build/test tool environment.
for name in ["qdbus", "plasma-apply-desktoptheme", "plasma-apply-colorscheme", "plasma-apply-cursortheme"]:
    assert (profile / "bin" / name).is_file(), f"Missing startup command: {name}"
assert (desktop / "share/color-schemes/Dracula.colors").is_file()
assert (desktop / "share/plasma/desktoptheme/breeze-dark").is_dir()
assert (desktop / "share/icons/Breeze_Light").is_dir()
assert (desktop / "share/icons/breeze-dark/index.theme").is_file()

with tempfile.TemporaryDirectory() as temp:
    home = Path(temp)
    env = os.environ | {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                       "XDG_DATA_HOME": str(home / ".local/share"), "XDG_DATA_DIRS": "/sentinel/share"}
    for key in ["__HM_SESS_VARS_SOURCED", "__NIX_PROFILES_SOURCED", "TERM"]:
        env.pop(key, None)

    # Test the real login environment setup, stopping before D-Bus/systemd.
    wrapper = (profile / "bin/start-plasma-workstation").read_text()
    preamble = re.split(r"\n[^\n]*dbus-update-activation-environment", wrapper, maxsplit=1)
    assert len(preamble) == 2, "Session must publish its environment to D-Bus"
    result = subprocess.run(["bash", "-c", preamble[0] + '\nenv -0\n'],
                            env=env, capture_output=True, check=True)
    variables = dict(item.split("=", 1) for item in result.stdout.decode().split("\0") if "=" in item)
    dirs = variables["XDG_DATA_DIRS"].split(":")
    for path in [str(desktop / "share"), "/usr/share", "/usr/share/ubuntu", "/var/lib/snapd/desktop", "/sentinel/share"]:
        assert path in dirs, (path, dirs)
    assert variables["XDG_CURRENT_DESKTOP"] == "KDE"
    assert variables["XDG_SESSION_TYPE"] == "wayland"
    assert variables["NIX_XDG_DESKTOP_PORTAL_DIR"].endswith("/share/xdg-desktop-portal/portals")
    assert Path(variables["LOCALE_ARCHIVE_2_27"]).is_file()

    # Run the actual pinned plasma-manager KConfig writer twice, redirecting
    # its absolute destination paths into the test home.
    activation = (generation / "activate").read_text()
    match = re.search(r"\$DRY_RUN_CMD (/nix/store/[^\s]+-plasma-config)", activation)
    assert match, "Missing Plasma activation command"
    command = shlex.split(Path(match[1]).read_text())
    settings = json.loads(Path(command[1]).read_text())
    def relocated(path):
        return str(home / Path(path).relative_to("/home/jonas"))
    settings = {relocated(path): value for path, value in settings.items()}
    data = home / "settings.json"
    data.write_text(json.dumps(settings))
    command[1] = str(data)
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
    rule = read_ini(home / ".config/kwinrulesrc")["1"]
    assert rule["wmclass"] == "wofi" and rule["placement"] == "5" and rule["placementrule"] == "2"
    shortcuts = read_ini(home / ".config/kglobalshortcutsrc")
    assert shortcuts["plasma-manager-commands.desktop"]["launch-wofi"].startswith("Meta+Space,")
    assert read_ini(home / ".config/katerc")["KTextEditor Renderer"]["Text Font"].startswith("Noto Sans Mono,")

    # The real autostart runner must use Bash for generated /bin/sh children.
    # ERR is deliberately triggered: a failed application must not be stamped
    # successful, and a successful script must not run again on the next login.
    manager = home / ".local/share/plasma-manager"
    scripts = manager / "scripts"
    scripts.mkdir(parents=True)
    child = scripts / "0_fixture.sh"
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
    runner.write_text((files / ".local/share/plasma-manager/run_all.sh").read_text().replace("/home/jonas/", str(home) + "/"))
    runner.chmod(0o755)
    subprocess.run([str(runner)], env=env, check=True)
    assert not (home / "success").exists(), "Failed script incorrectly stamped successful"
    (home / "allow-success").touch()
    subprocess.run([str(runner)], env=env, check=True)
    subprocess.run([str(runner)], env=env, check=True)
    assert (home / "applied").read_text() == "applied\n"

print("Login environment, theme assets, generated KConfig, idempotence and Bash autostart semantics passed.")
