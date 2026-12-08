"""Exercise apply's orchestration with command stubs; never invoke sudo/Nix.

Asserts the Kubuntu rebase's deployment order: read-only preflight, Ansible
system prerequisites, pinned Home Manager build, activation, read-only
postflight. Verifies that every failure path aborts before the next stage,
that a --check run never builds or activates Home Manager, and that all Nix
invocations enforce the committed lock file.
"""
import os
from pathlib import Path
import subprocess
import tempfile

repo = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory(prefix="deployment-test-") as temp:
    root = Path(temp)
    generation = root / "generation"
    generation.mkdir()
    activate = generation / "activate"
    activate.write_text('#!/usr/bin/env bash\\nprintf "activate\\\\n" >> "$TEST_LOG"\\n')
    activate.chmod(0o755)
    setup = root / "shell-env"
    setup.write_text('''
hostname() { printf '%s\\n' "${TEST_HOST:-laptop-xps}"; }
id() { printf '%s\\n' "${TEST_USER:-jonas}"; }
source() {
  if [[ $1 == /etc/os-release ]]; then
    ID=${TEST_OS_ID:-ubuntu}; VERSION_ID=${TEST_OS_VERSION:-26.04}
  else
    builtin source "$@"
  fi
}
nix() {
  printf 'nix %s\\n' "$*" >> "$TEST_LOG"
  if [[ $1 == develop ]]; then
    [[ ${TEST_ANSIBLE_FAIL:-0} == 0 ]] || return 1
    return 0
  fi
  if [[ $1 == build ]]; then
    [[ ${TEST_BUILD_FAIL:-0} == 0 ]] || return 1
    printf '%s\\n' "$TEST_GENERATION"
    return 0
  fi
  return 0
}
''')
    checker = root / "check-kubuntu-stub"
    checker.write_text('''#!/usr/bin/env bash
printf 'checker %s\\n' "${1:-full}" >> "$TEST_LOG"
if [[ -n ${1:-} && $1 == --preflight ]]; then
  [[ ${TEST_CHECK_PREFLIGHT_FAIL:-0} == 0 ]] || exit 1
  exit 0
fi
[[ ${TEST_CHECK_FAIL:-0} == 0 ]] || exit 1
exit 0
''')
    checker.chmod(0o755)
    env = os.environ | {"BASH_ENV": str(setup), "TEST_LOG": str(root / "calls"),
                        "TEST_GENERATION": str(generation), "CHECK_KUBUNTU": str(checker)}

    def run(args, **overrides):
        (root / "calls").write_text("")
        result = subprocess.run(["bash", str(repo / "scripts/apply"), *args],
                                cwd=root, env=env | overrides, capture_output=True, text=True)
        return result.returncode, (root / "calls").read_text()

    # Full happy path: preflight -> Ansible -> build -> activate -> postflight.
    code, calls = run(["laptop-xps"])
    assert code == 0, calls
    lines = calls.splitlines()
    assert lines[0] == "checker --preflight", calls
    assert lines[1].startswith("nix develop"), calls
    assert "--no-update-lock-file" in lines[1] and f"path:{repo}" in lines[1], calls
    assert f"{repo}/ansible/site.yml" in lines[1] and "--limit laptop-xps" in lines[1], calls
    assert "--ask-become-pass" in lines[1], calls
    assert lines[2].startswith("nix build"), calls
    assert "--no-update-lock-file" in lines[2], calls
    assert f"path:{repo}#homeConfigurations.laptop-xps.activationPackage" in lines[2], calls
    assert lines[3] == "activate", calls
    assert lines[4] == "checker full", calls

    # Home-only skips Ansible and preserves the build and verification stages.
    for args in [["laptop-xps", "--home-only"], ["--home-only"]]:
        code, calls = run(args, TEST_ANSIBLE_FAIL="1")
        assert code == 0, calls
        lines = calls.splitlines()
        assert len(lines) == 4 and lines[0] == "checker --preflight", calls
        assert lines[1].startswith("nix build") and "--no-update-lock-file" in lines[1], calls
        assert lines[2:] == ["activate", "checker full"], calls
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

    # A caller must not be able to replace or broaden the selected host limit.
    for args in (
        ["laptop-xps", "--limit", "all"],
        ["laptop-xps", "--limit=all"],
        ["laptop-xps", "-l", "all"],
        ["laptop-xps", "-lall"],
    ):
        code, calls = run(args)
        assert code == 2 and calls == "", (args, code, calls)

    # Host, user and release guard failures abort before any stage runs.
    assert run(["unknown"])[0] == 2
    assert run(["laptop-xps"], TEST_HOST="workstation-orcrb")[1] == ""
    assert run(["laptop-xps"], TEST_USER="root")[1] == ""
    assert run(["laptop-xps"], TEST_OS_VERSION="26.10")[1] == ""
    assert run(["laptop-xps"], TEST_OS_ID="debian")[1] == ""

    # Preflight failure aborts before Ansible and Home Manager.
    code, calls = run(["laptop-xps"], TEST_CHECK_PREFLIGHT_FAIL="1")
    assert code != 0 and calls == "checker --preflight\\n", calls

    # Ansible failure aborts before the Home Manager build and activation.
    code, calls = run(["laptop-xps"], TEST_ANSIBLE_FAIL="1")
    assert code != 0, calls
    assert "nix build" not in calls and "activate" not in calls and "checker full" not in calls

    # Build failure aborts before activation and the postflight.
    code, calls = run(["laptop-xps"], TEST_BUILD_FAIL="1")
    assert code != 0, calls
    assert "nix build" in calls and "activate" not in calls and "checker full" not in calls

    # Postflight failure fails the apply after activation.
    code, calls = run(["laptop-xps"], TEST_CHECK_FAIL="1")
    assert code != 0 and calls.endswith("checker full\\n"), calls

    # --check is a playbook simulation only: no build, no activation, and
    # the caller options are forwarded to Ansible verbatim.
    (root / "calls").write_text("")
    result = subprocess.run(["bash", str(repo / "scripts/apply"), "laptop-xps", "--check", "--diff"],
                            cwd=root, env=env, capture_output=True, text=True)
    calls = (root / "calls").read_text()
    assert result.returncode == 0, result.stderr
    assert calls.splitlines() == ["checker --preflight", [line for line in calls.splitlines() if line.startswith("nix develop")][0]], calls
    assert "--check" in calls and "--diff" in calls, calls
    assert "nix build" not in calls and "activate" not in calls and "checker full" not in calls

print("Preflight/Ansible-before-Home-Manager sequencing, fail-fast stages, "
      "--check isolation, immutable pins, local-host guards and immutable "
      "Ansible limits passed.")
