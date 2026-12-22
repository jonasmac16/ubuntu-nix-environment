"""Stub-driven regression coverage for the guarded APT upgrade helper."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

repo = Path(__file__).resolve().parent.parent
settings = json.loads(subprocess.check_output(
    ["python3", str(repo / "scripts/kubuntu-settings.py")], text=True
))["kubuntu"]
wrong_version = "99.10" if settings["version"] != "99.10" else "98.04"
wrong_codename = "wrongseries" if settings["ubuntu_codename"] != "wrongseries" else "otherseries"
with tempfile.TemporaryDirectory(prefix="system-upgrade-test-") as temp:
    root = Path(temp)
    calls = root / "calls"
    checker = root / "checker"
    checker.write_text("""#!/usr/bin/env bash
printf 'checker %s\\n' "${1:-full}" >> "$TEST_LOG"
exit 0
""")
    checker.chmod(0o755)
    sudo = root / "sudo"
    sudo.write_text("""#!/usr/bin/env bash
printf 'sudo' >> "$TEST_LOG"
printf ' <%s>' "$@" >> "$TEST_LOG"
printf '\\n' >> "$TEST_LOG"
case " $* " in
  *" update "*) [[ ${TEST_APT_UPDATE_FAIL:-0} == 0 ]] || exit 31 ;;
  *" --simulate "*) 
    [[ ${TEST_APT_SIM_FAIL:-0} == 0 ]] || exit 32
    if [[ ${TEST_HELD_BACK:-0} == 1 ]]; then printf '%s\\n' 'The following packages have been kept back:' '  plasma-workspace'; fi
    ;;
  *" upgrade "*) [[ ${TEST_APT_UPGRADE_FAIL:-0} == 0 ]] || exit 33 ;;
esac
if [[ ${TEST_REBOOT_AFTER_APT:-0} == 1 && " $* " == *" upgrade "* && " $* " != *" --simulate "* ]]; then : > "$REBOOT_REQUIRED_FILE"; fi
""")
    sudo.chmod(0o755)
    (root / "shell-env").write_text("""
hostname() { printf '%s\\n' "${TEST_HOST:-laptop-xps}"; }
id() { printf '%s\\n' "${TEST_USER:-jonas}"; }
dpkg() { printf '%s\\n' "${TEST_ARCH:-amd64}"; }
source() {
  if [[ $1 == /etc/os-release ]]; then
    ID=${TEST_OS_ID:-ubuntu}; VERSION_ID=${TEST_OS_VERSION:-$TEST_EXPECTED_VERSION}
    VERSION_CODENAME=${TEST_OS_CODENAME:-$TEST_EXPECTED_CODENAME}
    UBUNTU_CODENAME=${TEST_UBUNTU_CODENAME:-$TEST_EXPECTED_CODENAME}
  else
    builtin source "$@"
  fi
}
""")
    env = os.environ | {"TEST_EXPECTED_VERSION": settings["version"],
                        "TEST_EXPECTED_CODENAME": settings["ubuntu_codename"],
                        "BASH_ENV": str(root / "shell-env"), "TEST_LOG": str(calls),
                        "CHECK_KUBUNTU": str(checker), "SUDO_BIN": str(sudo),
                        "REBOOT_REQUIRED_FILE": str(root / "reboot-required")}

    def run(**overrides):
        calls.write_text("")
        (root / "reboot-required").unlink(missing_ok=True)
        result = subprocess.run(["bash", str(repo / "scripts/upgrade-system")],
                                cwd=root, env=env | overrides, capture_output=True, text=True)
        return result, calls.read_text()

    result, log = run()
    assert result.returncode == 0, result.stderr + log
    assert log.count("checker --preflight") == 2 and log.count("sudo ") == 3, log
    assert "--no-remove" in log and "--with-new-pkgs" in log and "--simulate" in log, log
    assert "full-upgrade" not in log and "dist-upgrade" not in log and "autoremove" not in log, log
    assert "--yes" not in log and " -y " not in log, log

    for variable, expected in [("TEST_APT_UPDATE_FAIL", 31), ("TEST_APT_SIM_FAIL", 32), ("TEST_APT_UPGRADE_FAIL", 33)]:
        result, log = run(**{variable: "1"})
        assert result.returncode == expected, (variable, result.returncode, log, result.stderr)
        apt_invocations = [
            line for line in log.splitlines()
            if "</usr/bin/apt-get>" in line
        ]
        assert " <update>" in apt_invocations[0], (apt_invocations, log)
        if variable == "TEST_APT_UPDATE_FAIL":
            assert len(apt_invocations) == 1, (apt_invocations, log)
        elif variable == "TEST_APT_SIM_FAIL":
            assert len(apt_invocations) == 2, (apt_invocations, log)
            assert " <--simulate>" in apt_invocations[1], apt_invocations
        else:
            assert len(apt_invocations) == 3, (apt_invocations, log)
            assert " <--simulate>" in apt_invocations[1], apt_invocations
            assert " <upgrade>" in apt_invocations[2], apt_invocations
            assert " <--simulate>" not in apt_invocations[2], apt_invocations

    result, log = run(TEST_REBOOT_AFTER_APT="1")
    assert result.returncode == 75 and log.count("sudo ") == 3, (result.returncode, log)
    result, log = run(TEST_HELD_BACK="1")
    assert result.returncode == 0 and "kept back" in result.stdout, result.stdout

    for overrides in [{"TEST_USER": "root"}, {"TEST_HOST": "other-host"},
                      {"TEST_OS_ID": "debian"}, {"TEST_OS_VERSION": wrong_version},
                      {"TEST_OS_CODENAME": wrong_codename}, {"TEST_UBUNTU_CODENAME": wrong_codename},
                      {"TEST_ARCH": "arm64"}, {"KUBUNTU_SETTINGS_FILE": str(root / "missing.yml")}]:
        result, log = run(**overrides)
        assert result.returncode != 0 and "sudo " not in log, (overrides, result.returncode, log)

print("APT helper guards, staged failure propagation, reboot stop, held-back output and conservative flags passed.")
