# BMRC HPC deployment

The synthetic host is built by GitHub CI. General BMRC permission was
reported by the operator. Live GPFS bootstrap, Home Manager activation and
read-only interactive entry succeeded. Live maintenance acceptance is
recorded below; integration with the Kubuntu branch requires separate CI. Concurrent Nix store operations are unsupported.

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
Rollback does not revert Git or research data. Applying an identical store
output preserves the existing current and previous pointers; duplicate
historical links can be removed by gc-hpc.

These commands require real runtime acceptance before use. Native Slurm,
modules and Apptainer remain authoritative. Nextflow and DataLad remain in existing shared Conda environments; Nix does not install them. No actual
account identity or secrets belong in Git.

## Minimal CLI scope

Native Git and tmux are retained. Use `scripts/tmux-hpc` from the native shell for the managed configuration; the native server cannot read the virtual-store config symlink directly. No jq, duf, dua, btop, scientific runtimes or transfer utilities are explicitly installed. Shared Conda environments are untouched. GPFS bootstrap and activation have been tested.

Yazi retains navigation and text helpers but omits multimedia preview tools. Home Manager manuals and systemd user integration are disabled. Native Git is explicitly selected. Tmux colours follow the shared palette. The quota threshold is a minimum, not a guarantee of peak usage.

## Shared interactive sessions and exclusive maintenance

BMRC tests found cross-node flock ineffective, while POSIX record locks and
SQLite DELETE-journal transaction exclusion succeeded. Nix 2.20.6 internally
uses flock and selects unix-dotfile SQLite VFS with WAL disabled. Concurrent
Nix store operations remain unsupported.

Bootstrap, apply, update, rollback and GC hold an exclusive POSIX record lock.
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
shared sessions and native tool interoperability were reported working.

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

## Entry points and optional automatic Bash entry

From the checkout use scripts/enter-hpc for a CLI shell, scripts/tmux-hpc
for a native tmux workspace, and scripts/update-hpc for maintenance in
a Slurm allocation. Add the checkout's scripts directory to native PATH
if bare command names are desired. Explicit entry is recommended.

### One-time native PATH setup

From the native Bash shell, back up ~/.bashrc and add the following line
once, replacing /absolute/path/to/checkout with your actual checkout path
(for example, your personal /well directory followed by
ubuntu-nix-environment):

```bash
cp -a ~/.bashrc ~/.bashrc.pre-hpc-path
cat >> ~/.bashrc <<'EOF'

# BMRC HPC deployment commands
export PATH="/absolute/path/to/checkout/scripts:$PATH"
EOF
```

Use a new native Bash session, or source ~/.bashrc if automatic entry is
disabled. Verify the commands:

```bash
command -v enter-hpc
command -v tmux-hpc
command -v update-hpc
```

This local PATH change does not enable automatic runtime entry and does
not require a Home Manager rebuild. Start tmux-hpc from the native shell
to use the dedicated bmrc-hpc socket; ordinary tmux retains its native
configuration. Run update-hpc only in an approved Slurm allocation after
closing all managed shells. To undo the PATH change, remove the added
export line from ~/.bashrc. Keep personal checkout paths out of Git.


After successful activation, apply-hpc --enable-auto-enter installs or
replaces a uniquely marked block in native ~/.bashrc. apply-hpc
--disable-auto-enter removes it. Plain apply and update leave it unchanged.
The helper backs up the file, checks Bash syntax and refuses symlinks or
ambiguous markers. Hook failure after activation is reported separately.
BMRC_HPC_SKIP=1 bash bypasses automatic entry; exit returns to native Bash.

tmux-hpc uses native /usr/bin/tmux with a separate bmrc-hpc socket and
the hpc session. It reads the declarative config through a short supervised
runtime command, then starts or attaches outside Bubblewrap. Each new pane
runs enter-hpc explicitly, even with automatic Bash entry disabled.
The wrapper refreshes the declarative configuration on existing servers when
creating or attaching to sessions, windows or panes. Existing panes are not
restarted.
Do not start tmux-hpc from inside enter-hpc. Detaching retains pane locks;
exit all managed panes before maintenance. Do not start a detached tmux
server inside Bubblewrap or kill supervisors to bypass locks.
Native tmux 2.7 workspace and completion were reported working; optional hook acceptance is not recorded. The new shared bindings and reload action require live verification on that version.

Managed tmux uses Ctrl+A as the prefix (Ctrl+A twice sends a literal Ctrl+A),
prefix then `|` or `-` for left/right or top/bottom splits, Alt-arrow for
pane navigation, and prefix then `r` to reload. Mouse interaction is enabled;
automatic renaming is disabled. The reload action re-materializes the active
generation's config through the native wrapper without restarting panes.
From the native shell it is also available as `tmux-hpc reload-config`.
Ordinary native tmux remains untouched.

Managed interactive Bash and explicitly initialized Zsh provide eza aliases
(`l`, `ls`, `ll`, `la`, `lt`, `lla`, `tree`) and conditional aliases
for available native commands: `grep`, `egrep`, `fgrep`, `ip`,
`rsync-copy`, `rsync-mirror`, `glow`, `hr`, `banner` and `clock`.
No additional Nix packages are installed for these aliases. Optional aliases
are omitted if their command is unavailable; hardware and network benchmark
aliases and daemon-management aliases are excluded. `rsync-mirror` retains
`--delete`: review the destination before use. Native shell startup files
and native Git configuration remain user-owned.

Use ordinary tmux commands through the wrapper, for example:

```bash
tmux-hpc new-session -s research
tmux-hpc new-session -d -s pipelines
tmux-hpc list-sessions
tmux-hpc attach-session -t pipelines
tmux-hpc switch-client -t research
tmux-hpc kill-session -t pipelines
```

Without arguments tmux-hpc attaches to or creates the hpc session. The
wrapper reserves -L, -S and -f to keep the dedicated socket and config.
Run the wrapper from native Bash; inside a managed pane use ordinary tmux
commands or key bindings to control the current server. Sessions are
node-local. Explicit shell commands passed to tmux override default-command
and are native unless they explicitly invoke enter-hpc.

HPC Starship uses native Bash for context probes, a bounded 1500 ms command
timeout and skips the modules command when LOADEDMODULES is empty.

Interactive entry constructs a temporary synthetic root, preserving host top-level mounts and symlinks while creating /nix only inside the namespace. It does not require a host /nix directory. The read-only mount was verified on a BMRC compute node.

The HPC profile declares the pinned glibc locale archive and en_GB.UTF-8. Runtime entry loads the archive from the active generation and clears LC_ALL for both interactive and command sessions. Native login shells remain unchanged; mixed native/Nix locale compatibility requires live testing.

Interactive Bash entry reapplies LANG=en_GB.UTF-8, clears LC_ALL and restores the selected Nix locale archive after native ~/.bashrc runs, before loading the HPC integration fragment. Native startup files are not modified.

## Bash completion

After adding the checkout scripts directory to PATH, add this to native
~/.bashrc (once):

```bash
if command -v tmux-hpc >/dev/null 2>&1; then
    source "$(dirname "$(command -v tmux-hpc)")/completions/tmux-hpc.bash"
fi
```

Source the file directly to enable completion in the current shell. The
completion discovers native tmux commands, aliases and short options and
queries only the bmrc-hpc socket for session, window and pane targets.
It also completes apply-hpc hook options. No Nix build is needed.
Completion does not change the native-only tmux-hpc execution restriction.
Managed Bash entry also loads the completion file automatically.


## Controlled garbage collection

Run from a native shell in an approved Slurm allocation. Close all managed
shells on all nodes, including detached tmux panes. The exclusive POSIX
lock also applies to preview; contention returns status 75.

```bash
gc-hpc --dry-run
gc-hpc --apply
```

The default is --dry-run. Preview lists obsolete generation links and
protected paths without running Nix or removing links. It streams the
pinned launcher archive to identify every bundled store path without
extracting files. It does not predict reclaimable bytes.

Apply validates current and previous generation pointers (previous is
optional on a first deployment), reads the registered-path inventory
and protects both generation closures plus all registered bootstrap
archive members and their closures. Unregistered bootstrap entries
are preserved physically, not registered or modified. The collector
verifies Nix recognises the registered direct roots before pruning
obsolete generation links. It intersects Nix's dead-path report with
the registered inventory, excludes protected paths, and calls
nix-store --delete only for the resulting explicit set. It never uses
unrestricted GC or --ignore-liveness. All other live Nix roots and
profiles remain authoritative. Other unregistered store entries are
also excluded from deletion. The pinned archive inventory and
protected closures are checked again after collection.

Startup backups, settings, research data and Conda environments are not
pruned. Do not run nix-collect-garbage -d or manually delete store paths.
The command reports runtime allocated bytes before/after and effective
home quota before/after. Quota can fluctuate due to other activity and
in-doubt allocations. A failed GC after pruning may leave obsolete links
removed; current and previous remain protected. Direct bootstrap roots
are retained conservatively. The bootstrap protection is specific to
the pinned unbundled v012 release; re-review it before changing the pin.
No automatic garbage collection is enabled.

## BMRC acceptance record (2026-12-15)

Operator-reported measurements, rounded where taken from du:

| Metric | Result |
| --- | --- |
| GPFS hard quota | 10 GiB |
| Quota used | 8,822,384 KiB (8.41 GiB) |
| In-doubt allocation | 20,480 KiB (20 MiB) |
| Effective free quota | 1,642,896 KiB (1.57 GiB) |
| Home disk usage | 8.6 GiB |
| Initial bootstrap | 437 MiB |
| Runtime after evaluation | 731 MiB |
| Pre-GC nix-portable runtime | 1.7 GiB |
| Nix cache | 21 MiB |
| Deployment state and backups | 40 KiB |
| Local settings | 1.5 KiB |
| Generation links / distinct generations | 6 / 3 |

The final runtime fits the existing quota; these are filesystem usage
measurements, not NAR closure sizes. The effective quota is the hard
limit minus used and in-doubt blocks. Future updates can require more
space. No personal account or checkout path is recorded.

Reported working: GPFS rootless bootstrap, sandboxed builds, cross-node
POSIX record locks, disposable SQLite rollback-journal write exclusion
and integrity, Home Manager activation, read-only Bubblewrap entry,
native Git/tmux/Slurm/Apptainer, automatic Bash initialization, UTF-8
locale archive, concurrent shells, named tmux sessions and panes, tmux
completion, detached-session lock retention, Nextflow and DataLad Conda
interoperability, and Starship timeout correction. Cross-node flock
failed; unrestricted concurrent Nix access is not supported. The
SQLite test does not certify Nix's internal unix-dotfile VFS.

Maintenance acceptance: unchanged generation pointers after update and
successful rollback in both directions were reported, with CLI smoke
checks and a read-only GPFS store after rollback. GC preview initially
rejected a certificate derivation file; discovery now requires installed
certificate output directories containing the actual CA bundle. Corrected
GC preview passed. Apply stopped before pruning because the bundled
Nix, channel source and CA bundle are physically present but unregistered.
Selective collection subsequently passed on BMRC using feature commit
42e8844f067004af8ca5e943dcfbd9ae958185c7. The preview found 51 bundled
paths and five obsolete deployment links. Apply completed with exit
status 0, deleted 1,490 registered dead paths and retained all 51
unregistered bundled paths. Both retained generations executed Starship,
Atuin and Yazi after GC; the GPFS store remained read-only. Rollback
in both directions succeeded and the newer generation was restored.

### Final post-GC storage

| Metric | Result |
| --- | --- |
| Runtime allocated bytes before GC | 1,761,016,320 |
| Runtime allocated bytes immediately after GC | 1,010,361,344 |
| Net runtime allocated bytes reclaimed | 750,654,976 (715.88 MiB) |
| Runtime reduction | 42.6% |
| Nix-reported space freed | 613.48 MiB |
| Final runtime after rollback tests (du) | 964 MiB |
| Final Nix evaluation cache (du) | 21 MiB |
| Final home usage (du) | 7.9 GiB |
| GPFS quota used | 8,171,824 KiB |
| GPFS in-doubt allocation | 719,728 KiB |
| Nominal free quota | 2,313,936 KiB (2.21 GiB) |
| Effective free quota | 1,594,208 KiB (1.52 GiB) |
| Deployment generation links retained | 2 |
| Registered dead paths deleted | 1,490 |
| Bundled archive paths preserved | 51 |

The filesystem allocation and Nix GC byte counts use different accounting
methods. The final effective quota includes in-doubt blocks; reclaimed
storage is not necessarily reflected immediately in GPFS quota reports.

Live maintenance acceptance is complete for the tested feature revision.
The optional automatic Bash hook has not been live-verified. Explicit
entry remains recommended. These results do not certify a subsequent
flake.lock update or merge with Kubuntu; rerun CI and relevant BMRC smoke
tests for the integrated revision before deployment.

### Maintenance acceptance procedure

From a native Slurm shell after all managed sessions exit, record current
and previous links, run update-hpc, and smoke-test enter-hpc. Roll back
and check the pointers and CLI, then roll back again to restore the
updated generation. Exit all managed shells before each maintenance
command. Preview gc-hpc, inspect the retained roots, then explicitly run
gc-hpc --apply. Verify current/previous and smoke-test entry and rollback
again. Record final quota and GC output; do not proceed after a failure.
