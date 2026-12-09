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
