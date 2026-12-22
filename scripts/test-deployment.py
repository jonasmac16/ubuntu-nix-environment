"""Exercise apply's orchestration with command stubs; never invoke sudo/Nix.

Asserts the Kubuntu rebase's deployment order: read-only preflight, Ansible
system prerequisites, pinned Home Manager build, activation, read-only
postflight. Verifies that every failure path aborts before the next stage,
that a --check run never builds or activates Home Manager, and that all Nix
invocations enforce the committed lock file.
"""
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
with tempfile.TemporaryDirectory(prefix="deployment-test-") as temp:
    root = Path(temp)
    generation = root / "generation"
    generation.mkdir()
    activate = generation / "activate"
    activate.write_text('#!/usr/bin/env bash\nprintf "activate\n" >> "$TEST_LOG"\n')
    activate.chmod(0o755)
    upgrade = root / "upgrade-system-stub"
    upgrade.write_text("""#!/usr/bin/env bash
printf 'upgrade\n' >> "$TEST_LOG"
[[ ${TEST_UPGRADE_FAIL:-0} == 0 ]] || exit 1
if [[ ${TEST_REBOOT_AFTER_UPGRADE:-0} == 1 ]]; then : > "$REBOOT_REQUIRED_FILE"; fi
""")
    upgrade.chmod(0o755)
    setup = root / "shell-env"
    setup.write_text('''
hostname() { printf '%s\n' "${TEST_HOST:-laptop-xps}"; }
id() { printf '%s\n' "${TEST_USER:-jonas}"; }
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
nix() {
  printf 'nix %s\n' "$*" >> "$TEST_LOG"
  if [[ $1 == develop ]]; then
    [[ ${TEST_ANSIBLE_FAIL:-0} == 0 ]] || return 1
    if [[ ${TEST_REBOOT_AFTER_ANSIBLE:-0} == 1 ]]; then : > "$REBOOT_REQUIRED_FILE"; fi
    return 0
  fi
  if [[ $1 == build ]]; then
    [[ ${TEST_BUILD_FAIL:-0} == 0 ]] || return 1
    printf '%s\n' "$TEST_GENERATION"
    return 0
  fi
  return 0
}
''')
    checker = root / "check-kubuntu-stub"
    checker.write_text('''#!/usr/bin/env bash
printf 'checker %s\n' "${1:-full}" >> "$TEST_LOG"
if [[ -n ${1:-} && $1 == --preflight ]]; then
  [[ ${TEST_CHECK_PREFLIGHT_FAIL:-0} == 0 ]] || exit 1
  exit 0
fi
[[ ${TEST_CHECK_FAIL:-0} == 0 ]] || exit 1
exit 0
''')
    checker.chmod(0o755)
    env = os.environ | {"TEST_EXPECTED_VERSION": settings["version"],
                        "TEST_EXPECTED_CODENAME": settings["ubuntu_codename"],
                        "BASH_ENV": str(setup), "TEST_LOG": str(root / "calls"),
                        "TEST_GENERATION": str(generation), "CHECK_KUBUNTU": str(checker),
                        "SYSTEM_UPGRADE_HELPER": str(upgrade),
                        "REBOOT_REQUIRED_FILE": str(root / "reboot-required")}

    def run(args, **overrides):
        (root / "calls").write_text("")
        (root / "reboot-required").unlink(missing_ok=True)
        result = subprocess.run(["bash", str(repo / "scripts/apply"), *args],
                                cwd=root, env=env | overrides, capture_output=True, text=True)
        return result.returncode, (root / "calls").read_text()

    # Full happy path: preflight -> Ansible -> build -> activate -> postflight.
    code, calls = run(["laptop-xps"])
    assert code == 0, calls
    lines = calls.splitlines()
    assert lines[0] == "checker --preflight", calls
    assert lines[1] == "upgrade", calls
    assert lines[2].startswith("nix develop"), calls
    assert "--no-update-lock-file" in lines[2] and f"path:{repo}" in lines[2], calls
    assert f"{repo}/ansible/site.yml" in lines[2] and "--limit laptop-xps" in lines[2], calls
    assert "--ask-become-pass" in lines[2], calls
    assert '"kubuntu":' in lines[2] and settings["ubuntu_codename"] in lines[2], calls
    assert lines[3].startswith("nix build"), calls
    assert "--no-update-lock-file" in lines[3], calls
    assert f"path:{repo}#homeConfigurations.laptop-xps.activationPackage" in lines[3], calls
    assert lines[4] == "activate", calls
    assert lines[5] == "checker full", calls

    # Home-only skips Ansible and preserves the build and verification stages.
    for args in [["laptop-xps", "--home-only"], ["--home-only"]]:
        code, calls = run(args, TEST_ANSIBLE_FAIL="1")
        assert code == 0, calls
        lines = calls.splitlines()
        assert len(lines) == 4 and lines[0] == "checker --preflight", calls
        assert lines[1].startswith("nix build") and "--no-update-lock-file" in lines[1], calls
        assert lines[2:] == ["activate", "checker full"], calls
        assert "upgrade" not in calls and "nix develop" not in calls, calls
    for args in [["--home-only", "--check"], ["laptop-xps", "--check", "--home-only"]]:
        assert run(args) == (2, ""), args
    code, calls = run(["--home-only"], TEST_BUILD_FAIL="1")
    assert code != 0 and "activate" not in calls and "checker full" not in calls, calls

    # Caller-supplied Ansible options are forwarded to the playbook.
    code, calls = run(["workstation-orcrb", "--extra-vars", "k=v"], TEST_HOST="workstation-orcrb")
    assert code == 0, calls
    develop = [line for line in calls.splitlines() if line.startswith("nix develop")]
    assert develop and "--extra-vars k=v" in develop[0], calls
    assert "--limit workstation-orcrb" in develop[0], calls

    # Host, user and release guard failures abort before any stage runs.
    assert run(["unknown"])[0] == 2
    assert run(["laptop-xps"], TEST_HOST="workstation-orcrb")[1] == ""
    assert run(["laptop-xps"], TEST_USER="root")[1] == ""
    for overrides in [{"TEST_OS_VERSION": wrong_version}, {"TEST_OS_CODENAME": wrong_codename},
                      {"TEST_UBUNTU_CODENAME": wrong_codename}, {"TEST_ARCH": "arm64"},
                      {"KUBUNTU_SETTINGS_FILE": str(root / "missing.yml")}]:
        code, calls = run(["laptop-xps"], **overrides)
        assert code != 0 and not calls, (overrides, code, calls)
    assert run(["laptop-xps"], TEST_OS_ID="debian")[1] == ""

    # A fixture changes shell host matching and the exact Ansible input together.
    fixture = root / "settings.yml"
    fixture.write_text(
        'kubuntu:\n  version: "' + wrong_version + '"\n'
        '  release_name: "Fixture Release"\n  ubuntu_codename: "' + wrong_codename + '"\n'
        '  architecture: "amd64"\n'
    )
    code, calls = run(["laptop-xps", "--check"], KUBUNTU_SETTINGS_FILE=str(fixture),
                      TEST_OS_VERSION=wrong_version, TEST_OS_CODENAME=wrong_codename,
                      TEST_UBUNTU_CODENAME=wrong_codename)
    assert code == 0 and wrong_version in calls and wrong_codename in calls and "Fixture Release" in calls, calls
    code, calls = run(["laptop-xps"], KUBUNTU_SETTINGS_FILE=str(fixture))
    assert code != 0 and not calls, calls

    # Preflight failure aborts before Ansible and Home Manager.
    code, calls = run(["laptop-xps"], TEST_CHECK_PREFLIGHT_FAIL="1")
    assert code != 0 and calls == "checker --preflight\n", calls

    # Ansible failure aborts before the Home Manager build and activation.
    code, calls = run(["laptop-xps"], TEST_ANSIBLE_FAIL="1")
    assert code != 0, calls
    assert "upgrade" in calls and "nix build" not in calls and "activate" not in calls and "checker full" not in calls

    # Build failure aborts before activation and the postflight.
    code, calls = run(["laptop-xps"], TEST_BUILD_FAIL="1")
    assert code != 0, calls
    assert "nix build" in calls and "activate" not in calls and "checker full" not in calls

    # Postflight failure fails the apply after activation.
    code, calls = run(["laptop-xps"], TEST_CHECK_FAIL="1")
    assert code != 0 and calls.endswith("checker full\n"), calls

    # --check is a playbook simulation only: no build, no activation, and
    # the caller options are forwarded to Ansible verbatim.
    (root / "calls").write_text("")
    result = subprocess.run(["bash", str(repo / "scripts/apply"), "laptop-xps", "--check", "--diff"],
                            cwd=root, env=env, capture_output=True, text=True)
    calls = (root / "calls").read_text()
    assert result.returncode == 0, result.stderr
    assert calls.splitlines() == ["checker --preflight", [line for line in calls.splitlines() if line.startswith("nix develop")][0]], calls
    assert "upgrade" not in calls, calls
    assert "--check" in calls and "--diff" in calls, calls
    assert "nix build" not in calls and "activate" not in calls and "checker full" not in calls

    # --skip-system-upgrade skips only APT; Ansible and Home Manager still run.
    code, calls = run(["laptop-xps", "--skip-system-upgrade"])
    assert code == 0 and calls.splitlines()[0] == "checker --preflight", calls
    assert calls.splitlines()[1].startswith("nix develop") and "upgrade" not in calls, calls

    code, calls = run(["laptop-xps"], TEST_UPGRADE_FAIL="1")
    assert code != 0 and calls.splitlines() == ["checker --preflight", "upgrade"], calls

    # Reboot-required before APT, after APT, or after Ansible blocks activation.
    (root / "calls").write_text("")
    (root / "reboot-required").touch()
    result = subprocess.run(["bash", str(repo / "scripts/apply"), "laptop-xps"],
                            cwd=root, env=env, capture_output=True, text=True)
    calls = (root / "calls").read_text()
    assert result.returncode == 75 and calls == "checker --preflight\n", (result.returncode, calls)
    code, calls = run(["laptop-xps"], TEST_REBOOT_AFTER_UPGRADE="1")
    assert code == 75 and calls == "checker --preflight\nupgrade\n", (code, calls)
    code, calls = run(["laptop-xps"], TEST_REBOOT_AFTER_ANSIBLE="1")
    assert code == 75 and "nix develop" in calls and "nix build" not in calls and "activate" not in calls, (code, calls)

    for args in [
        ["laptop-xps", "--skip-system-upgrade", "--skip-system-upgrade"],
        ["laptop-xps", "--skip-system-upgrade", "--check"],
        ["laptop-xps", "--home-only", "--skip-system-upgrade"],
        ["laptop-xps", "--check", "-C"],
        ["laptop-xps", "--diff", "-D"],
        ["laptop-xps", "--home-only", "--diff"],
    ]:
        code, calls = run(args)
        assert code == 2 and calls == "", (args, code, calls)

    code, calls = run(["laptop-xps", "--vault-id", "ci@prompt"])
    assert code == 0, calls
    ansible_line = next(line for line in calls.splitlines() if line.startswith("nix develop"))
    assert "--vault-id ci@prompt" in ansible_line and "--ask-vault-pass" not in ansible_line, ansible_line

    code, calls = run(["laptop-xps", "--skip-system-upgrade", "--extra-vars", "k=v"])
    ansible_line = next(line for line in calls.splitlines() if line.startswith("nix develop"))
    assert "--extra-vars k=v" in ansible_line and "--skip-system-upgrade" not in ansible_line, ansible_line

    update_source = (repo / "scripts/update").read_text()
    assert "apt-get" not in update_source and update_source.count('"$repo/scripts/apply" "$host"') == 1

print("Preflight/upgrade/Ansible/reboot-gate/Home Manager sequencing, fail-fast stages, "
      "--check isolation, immutable pins and local-host guards passed.")
