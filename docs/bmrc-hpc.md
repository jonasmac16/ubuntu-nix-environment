# BMRC HPC (development profile)

The synthetic x86_64-linux host is built by Native validation. It does not
import Plasma or Ansible. The existing lock is retained.

Deployment is **not supported yet**: administrator permission, pinned
Bubblewrap launcher integrity, shared Lustre SQLite locking, runtime entry,
activation and rollback must be verified before enabling deployment.
Basic namespace probes on a login and one compute node succeeded, but do
not establish permission or Nix compatibility. Do not install or activate
on BMRC yet. Do not use PRoot as an automatic fallback.

Native Slurm, modules and Apptainer remain authoritative. The optional
Nextflow configuration is a candidate only: verify effective settings and
aggregate scheduler queries against the pinned runtime before use.
No scheduler queries are made by the prompt. No research data or actual
account identity belongs in Git. CI uses a synthetic account.

Build in GitHub Actions with the existing scripts/check workflow.
Real cluster acceptance is separate.
