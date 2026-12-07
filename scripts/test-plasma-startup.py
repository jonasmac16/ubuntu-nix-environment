"""Exercise optional Rounded Corners startup without a live KDE session."""
import os
from pathlib import Path
import subprocess
import tempfile

repo = Path(__file__).resolve().parent.parent
source = (repo / "home/desktop/kwin/restore-rounded-corners.sh").read_text()

with tempfile.TemporaryDirectory(prefix="plasma-startup-") as temp:
    root = Path(temp)
    # Redirect only the distro commands in the test copy, never in production.
    script = root / "restore.sh"
    script.write_text(source.replace("/usr/bin/", str(root) + "/"))
    stubs = {
        "dpkg-query": """#!/bin/bash
[[ $PACKAGE == present ]] || exit 1
printf 'install ok installed'
""",
        "kwriteconfig6": """#!/bin/bash
echo write >> "$LOG"
""",
        "qdbus6": """#!/bin/bash
case "$*" in
  *loadedEffects*)
    [[ $READY == yes ]] || exit 1
    if [[ $LOADED == yes || -f $STATE ]]; then
      echo kwin4_effect_shapecorners
    fi
    ;;
  *reconfigure) echo reconfigure >> "$LOG" ;;
  *loadEffect*)
    echo load >> "$LOG"
    [[ $LOAD_OK == yes ]] && touch "$STATE"
    ;;
esac
exit 0
""",
        "sleep": "#!/bin/bash\nexit 0\n",
    }
    for name, body in stubs.items():
        path = root / name
        path.write_text(body)
        path.chmod(0o755)

    def run(**overrides):
        log = root / "calls"
        state = root / "loaded"
        log.write_text("")
        state.unlink(missing_ok=True)
        env = os.environ | {
            "PATH": str(root) + ":" + os.environ["PATH"],
            "LOG": str(log), "STATE": str(state),
            "PACKAGE": "present", "READY": "yes",
            "LOADED": "no", "LOAD_OK": "yes",
        } | overrides
        result = subprocess.run(["bash", str(script)], env=env,
                                capture_output=True, text=True, timeout=10)
        return result.returncode, log.read_text()

    assert run(PACKAGE="absent") == (0, "")
    assert run(READY="no") == (1, "")
    assert run(LOADED="yes") == (0, "write\nreconfigure\n")
    assert run() == (0, "write\nreconfigure\nload\n")
    assert run(LOAD_OK="no") == (1, "write\nreconfigure\nload\n")

print("Rounded Corners optional package, readiness and load verification passed.")


# Exercise the actual Nix runner body with only its interpolated paths replaced.
module = (repo / "home/desktop/startup.nix").read_text()
body = module.split('xdg.dataFile."plasma-manager/run_all.sh".text = lib.mkForce ', 1)[1]
body = body.split("''", 2)[1]
with tempfile.TemporaryDirectory(prefix="plasma-runner-") as temp:
    root = Path(temp)
    scripts = root / "plasma-manager/scripts"
    scripts.mkdir(parents=True)
    log = root / "calls"
    restart = root / "plasma-manager/services_to_restart"
    runner = root / "runner.sh"
    for key, value in {
        "${pkgs.bash}/bin/bash": "/bin/bash",
        "${config.home.homeDirectory}": str(root),
        "${config.xdg.dataHome}": str(root),
        "${config.programs.plasma.startup.scriptsDir}": "scripts",
        "/usr/bin/systemctl": str(root / "systemctl"),
    }.items():
        body = body.replace(key, value)
    runner.write_text(body)
    stub = root / "systemctl"
    stub.write_text('#!/bin/bash\nprintf "%s\\n" "$*" >> "$LOG"\n[[ $* != *bad.service ]]\n')
    stub.chmod(0o755)
    for name, code in {
        "1_first.sh": 'echo first >> "$LOG"\nexit "$FIRST_STATUS"\n',
        "2_second.sh": 'echo second >> "$LOG"\nprintf "%s\\n" z.service a.service a.service "$EXTRA_SERVICE" > "$RESTART"\n',
    }.items():
        child = scripts / name
        child.write_text(code)
        child.chmod(0o755)
    def run_runner(first="0", service="a.service"):
        log.write_text("")
        restart.write_text("stale.service\n")
        result = subprocess.run(
            ["bash", str(runner)],
            env=os.environ | {"LOG": str(log), "RESTART": str(restart),
                              "FIRST_STATUS": first, "EXTRA_SERVICE": service},
            capture_output=True, text=True, timeout=10,
        )
        return result.returncode, log.read_text().splitlines()

    expected = ["first", "second", "--user restart a.service", "--user restart z.service"]
    assert run_runner() == (0, expected)
    assert run_runner(first="1") == (1, expected)
    assert run_runner(service="bad.service") == (1, [
        "first", "second", "--user restart a.service",
        "--user restart bad.service", "--user restart z.service",
    ])

print("Plasma runner ordering, deduplication and failure propagation passed.")
