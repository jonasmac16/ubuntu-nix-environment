"""Exercise apply's orchestration with command stubs; never invoke sudo/Nix."""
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
    activate.write_text('#!/usr/bin/env bash\nprintf "activate\\n" >> "$TEST_LOG"\n')
    activate.chmod(0o755)
    setup = root / "shell-env"
    setup.write_text('''
hostname() { printf '%s\\n' "${TEST_HOST:-laptop-xps}"; }
id() { printf '%s\\n' "${TEST_USER:-jonas}"; }
source() {
  if [[ $1 == /etc/os-release ]]; then
    ID=ubuntu; VERSION_ID=26.04
  else
    builtin source "$@"
  fi
}
nix() {
  printf 'nix %s\\n' "$*" >> "$TEST_LOG"
  if [[ $1 == build ]]; then
    [[ ${TEST_BUILD_FAIL:-0} == 0 ]] || return 1
    printf '%s\\n' "$TEST_GENERATION"
  fi
}
''')
    env = os.environ | {"BASH_ENV": str(setup), "TEST_LOG": str(root / "calls"),
                       "TEST_GENERATION": str(generation)}

    def run(args, **overrides):
        (root / "calls").write_text("")
        result = subprocess.run(["bash", str(repo / "scripts/apply"), *args],
                                cwd=root, env=env | overrides, capture_output=True, text=True)
        return result.returncode, (root / "calls").read_text()

    code, calls = run(["laptop-xps"])
    assert code == 0, calls
    lines = calls.splitlines()
    assert len(lines) == 3 and lines[1] == "activate", calls
    assert "--no-update-lock-file" in lines[0] and "--no-update-lock-file" in lines[2]
    assert f"path:{repo}#homeConfigurations.laptop-xps.activationPackage" in lines[0]
    assert f"{repo}/ansible/site.yml" in lines[2] and "--limit laptop-xps" in lines[2]
    assert run(["unknown"])[0] == 2
    assert run(["laptop-xps"], TEST_HOST="workstation-orcrb")[1] == ""
    assert run(["laptop-xps"], TEST_USER="root")[1] == ""
    code, calls = run(["laptop-xps"], TEST_BUILD_FAIL="1")
    assert code != 0 and "activate" not in calls and "develop" not in calls
print("Apply sequencing, immutable pins, working-directory independence and early failures passed.")
