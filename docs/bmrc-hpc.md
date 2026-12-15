# BMRC HPC deployment (experimental)

The synthetic host is built by Native validation. General BMRC permission
was reported by the owner; basic Bubblewrap probes passed on login and one
compute node. Actual Nix activation and cross-node store locking remain
unverified. Do not treat this interface as production-ready.

## Launcher and identity

The repository pins nix-portable v012 and its x86_64 SHA-256 in
home/hpc/nix-portable.lock. The digest was supplied by the operator after
runtime testing; it is not independently authenticated upstream. Bootstrap
can download the pinned asset over HTTPS and verifies the digest before
execution. Existing mismatched binaries are rejected, never replaced.
Set BMRC_WELL to approved personal research storage and BMRC_POLICY_APPROVED=yes.
Set BMRC_NIX_STORAGE to an approved writable GPFS parent (defaults to HOME).
Lustre is rejected because nix-portable v012 failed removing lustre.lov.
The failed Lustre store is left untouched. Home-backed storage uses mmlsquota and subtracts in-doubt blocks. Other approved GPFS locations require an operator-supplied BMRC_FREE_BYTES estimate. Bootstrap and apply use stage-specific minimum free space.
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
builds with explicit identity inputs and no lock update, one local job and core after a conservative dry-run name check, retains generation links and backs up startup files.
Unexpected build names must be resolved on approved build infrastructure. The name check is not a security boundary; cache availability can change between planning and building.
Existing conflicting files must be resolved manually, never forced.

Use enter-hpc to enter the runtime. Default interactive Bash entry sources
native ~/.bashrc, restores the CLI profile PATH and automatically loads
~/.config/bmrc-hpc/bash-init; Zsh users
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

Yazi retains navigation and text helpers but omits multimedia preview tools. Home Manager manuals and systemd user integration are disabled. Native Git is explicitly selected. Tmux colours follow the shared palette. The quota threshold is a minimum, not a guarantee of peak usage.

## Shared interactive sessions and exclusive maintenance

BMRC tests found cross-node flock ineffective, while POSIX record locks and
SQLite DELETE-journal transaction exclusion succeeded. Nix 2.20.6 internally
uses flock and selects unix-dotfile SQLite VFS with WAL disabled. Concurrent
Nix store operations remain unsupported.

Bootstrap, apply, update and rollback hold an exclusive POSIX record lock.
enter-hpc holds a shared lock and launches native Bash directly with Bubblewrap,
without invoking Nix or opening its database. The physical runtime tree and
virtual /nix/store are mounted read-only. Multiple managed shells may coexist
across nodes. Exit all managed shells before maintenance. Default interactive Bash entry loads the integration automatically. Native
shell startup is retained. `enter-hpc -c 'command'` skips interactive startup.

This is an operational boundary, not a security sandbox: other host path
aliases may expose the same physical files. Do not invoke Nix, nix-portable,
garbage collection or store-writing tools inside or alongside managed shells.
Do not detach processes that use the store beyond the lifetime of their
supervised session (including a new detached tmux server); use native tmux
outside the runtime and enter separately in each pane. Forced supervisor
termination can release the lock before descendants stop. Verify no such
processes remain before maintenance. Direct Bubblewrap entry, cross-node
shared sessions and native tool interoperability require live acceptance.

## Persistent local settings

Create ~/.config/bmrc-hpc-local/settings.conf with mode 0600. It is a data
file (literal KEY=value, no quotes or shell expansions), not a shell script.
For example, replacing the path with your actual approved directory:

```ini
BMRC_WELL=/well/GROUP/users/USER
BMRC_POLICY_APPROVED=yes
```

After runtime acceptance add BMRC_RUNTIME_ACCEPTED=yes. Explicit environment
variables override local settings; the repository checksum cannot be overridden.
The launcher defaults to BMRC_WELL/.local/bin/nix-portable-v012 and storage
defaults to HOME. Existing environment.sh files are not executed automatically;
migrate their values to settings.conf. No personal paths belong in Git.

## Optional automatic Bash entry

After apply-hpc and manual enter-hpc have succeeded, back up ~/.bashrc
and append the following block, replacing the checkout path with the actual
absolute path. Keep the native startup configuration above the block.

```bash
cp -a ~/.bashrc ~/.bashrc.pre-bmrc-hpc
# Append once, not on every deployment:
# BEGIN BMRC HPC
if [[ $- == *i* && ${BMRC_HPC_SESSION:-0} != 1 && ${BMRC_HPC_SKIP:-0} != 1 ]]; then
    _bmrc_enter="/absolute/path/to/checkout/scripts/enter-hpc"
    if [[ -x $_bmrc_enter ]]; then
        "$_bmrc_enter"
    fi
    unset _bmrc_enter
fi
# END BMRC HPC
```

The copy command is a one-time backup command, not part of the startup block.
Remove the marked block to disable automatic entry. Use BMRC_HPC_SKIP=1
bash for a native interactive shell without automatic entry. Exit a managed
shell to return to the native parent. Do not source ~/.bashrc repeatedly
from a native shell unless you intend to enter the runtime.

Start native tmux from the native parent, not from enter-hpc. A detached
server launched inside Bubblewrap can retain the mount namespace after the
supervising shell exits, invalidating the shared-lock lifetime assumption.
New panes in a native tmux server can use the automatic Bash entry hook.
Close managed shells in all panes (including detached sessions) before
maintenance. Do not kill the supervisor to bypass lock contention.

Automatic installation by apply-hpc is a proposed opt-in enhancement, not
currently implemented. It should back up the existing file, insert or replace
only a uniquely marked block after successful activation, and provide an
explicit disable operation. Never replace the entire native startup file.
