# BMRC HPC deployment (experimental)

The synthetic host is built by Native validation. General BMRC permission
was reported by the owner; basic Bubblewrap probes passed on login and one
compute node. Actual Nix activation and cross-node store locking remain
unverified. Do not treat this interface as production-ready.

## Launcher and identity

The candidate is nix-portable v012 (upstream README and default.nix at
that tag inspected). The release API provides no SHA-256 digest; obtain
and independently verify the binary before executing it. No automatic
download or PRoot fallback is provided. Set BMRC_NIX_PORTABLE to its
absolute executable path, BMRC_NIX_SHA256 to the verified digest,
BMRC_WELL to approved personal research storage and BMRC_POLICY_APPROVED=yes.
Set BMRC_NIX_STORAGE to an approved writable GPFS parent (defaults to HOME).
Lustre is rejected because nix-portable v012 failed removing lustre.lov.
The failed Lustre store is left untouched. Set BMRC_FREE_BYTES from a current
quota check before bootstrap or apply; the guard requires 3 GiB free.
This is an operator-supplied estimate, not an automated quota measurement.
CI enforces a 2 GiB NAR closure target; launcher overhead, caches and
retained generations are additional.
The account and home are derived from the current account. NP_LOCATION
is the parent of .nix-portable, not the store directory itself.

## Procedure

Run bootstrap-hpc in an approved allocation, then check-hpc. Verify
shared store locking, launcher compatibility and executable visibility
on login and compute nodes before setting BMRC_RUNTIME_ACCEPTED=yes.
This flag records operator acceptance; it does not perform those tests.
Use apply-hpc in an approved allocation. It requires a clean checkout,
builds with explicit identity inputs and no lock update or local builds
(max-jobs 0), retains generation links and backs up startup files.
Cache misses must be resolved on approved build infrastructure.
Existing conflicting files must be resolved manually, never forced.

Use enter-hpc to enter the runtime and explicitly source
~/.config/bmrc-hpc/bash-init in an interactive Bash shell; Zsh users
can source zsh-init inside the runtime. Do not replace native startup
files or change the account shell. Use rollback-hpc in an allocation
to reactivate the previous retained generation. Startup backups are
under the private .bmrc-hpc-state directory in BMRC_NIX_STORAGE; restore manually if needed.
update-hpc performs a fast-forward-only pull and delegates to apply.
Rollback does not revert Git or research data.

These commands require real runtime acceptance before use. Native Slurm,
modules and Apptainer remain authoritative. Nextflow and DataLad remain in existing shared Conda environments; Nix does not install them. No actual
account identity or secrets belong in Git.

## Minimal CLI scope

Native Git and tmux are retained. Use `tmux -f ~/.config/bmrc-hpc/tmux.conf` for the optional declarative configuration (new server only). No jq, duf, dua, btop, scientific runtimes or transfer utilities are explicitly installed. Shared Conda environments are untouched. The GPFS bootstrap still requires real runtime validation.
