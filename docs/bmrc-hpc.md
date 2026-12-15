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
Live tmux 2.7 and hook acceptance remain required.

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

Interactive entry constructs a temporary synthetic root, preserving host top-level mounts and symlinks while creating /nix only inside the namespace. It does not require a host /nix directory. Live mount compatibility remains to be tested.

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
