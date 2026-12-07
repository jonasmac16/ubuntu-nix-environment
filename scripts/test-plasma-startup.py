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
