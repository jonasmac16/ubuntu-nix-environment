"""Offline HPC context regression checks."""
import os
from pathlib import Path
import subprocess

repo = Path(__file__).resolve().parent.parent
script = repo / "home/hpc/context.sh"
env = {"PATH": os.defpath}
assert subprocess.check_output(["bash", script, "slurm"], env=env, text=True) == "unallocated"
env.update(SLURM_JOB_ID="123", SLURM_ARRAY_TASK_ID="4", SLURM_CPUS_PER_TASK="8")
assert subprocess.check_output(["bash", script, "slurm"], env=env, text=True) == "job:123 array:4 cpu/task:8"
env["LOADEDMODULES"] = "bad\nvalue"
assert subprocess.check_output(["bash", script, "modules"], env=env, text=True) == "modules:bad_value"
assert "bmrc-hpc" not in (repo / "ansible/inventory/hosts.yml").read_text()
assert "bmrc-hpc" not in (repo / ".github/kubuntu-integration-inventory.yml").read_text()

profile = (repo / "home/profiles/hpc.nix").read_text()
packages = profile.split("home.packages = with pkgs; [", 1)[1].split("];", 1)[0].split()
assert set(packages) == {"fd", "bat", "delta"}
assert "bmrc-hpc/tmux.conf" in profile
assert "../terminal/git.nix" not in profile
assert "programs.tmux" not in profile
assert "import ../terminal/aliases.nix" in profile
assert 'xdg.configFile."bmrc-hpc/aliases".text = aliasInit;' in profile
assert profile.count('/bmrc-hpc/aliases"') == 2
assert "command -v" in profile
assert "programs.bash.enable = true" not in profile
assert "programs.zsh.enable = true" not in profile
runtime = (repo / "scripts/hpc-runtime").read_text()
assert "BMRC_NIX_STORAGE:-$HOME" in runtime
assert "lustre.lov" in runtime
assert "2700) chmod g-s" in runtime

import runpy
quota = runpy.run_path(str(repo / "scripts/hpc-quota.py"))["free_bytes"]
assert quota("WTGPFS3 users USR 7882976 10485760 10485760 110352 none") == 2552250368
validate = runpy.run_path(str(repo / "scripts/hpc-build-plan.py"))["validate"]
validate("these 1 derivations will be built:\n  /nix/store/" + "a"*32 + "-home-manager-generation.drv")
try:
    validate("these 1 derivations will be built:\n  /nix/store/" + "a"*32 + "-gcc.drv")
except ValueError:
    pass
else:
    raise AssertionError("Unexpected build accepted")

assert 'home.sessionVariables.LOCALE_ARCHIVE' in profile
assert 'pkgs.glibcLocales' in profile
assert 'bmrc-hpc/locale-archive' in profile
