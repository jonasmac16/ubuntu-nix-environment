# Unified storage: manifest (implementation in progress)

The public version-1 manifest is `storage/locations.json`. Each location
has a case-sensitive safe name, `backupExclude` (boolean), and a list of
`backends`. An empty list means unconfigured on all hosts. A host not
covered by any backend is unconfigured, not an absent enrolled device.
All seven canonical names are present and disabled initially, including
OneDrive: this does not disable or alter the existing OneDrive client.

Each backend has a `kind` and `hosts` (an explicit nonempty list of personal
host names, or `"all-personal"`). Internal drives require exactly one host.
A logical name may have different backends on disjoint hosts. The supported
kinds and their additional fields are:

- `internal` / `portable`: `filesystem` (ext4, btrfs, exfat or ntfs), exactly
  one of `uuid` or `identityRef`, optional `mountPolicy`, `dump`, `passNo`.
  Default policy is always for internal, on-demand for portable; default
  dump is 0 and fsck pass is 2 for ext4, 0 otherwise. Filesystem support
  and actual fsck behavior still require target verification.
- `nfs`: `sourceRef`, `nfsVersion` (3, 4, 4.0, 4.1, 4.2 as a string), optional
  `mountPolicy` (default on-demand). No SMB/SSHFS without separate need.
- `sync`: `client` (onedrive or nextcloud matching the location); enabling
  a manifest entry alone is not permission to migrate or start a client.

Mount backends may specify an optional `options` object with boolean
readOnly, nosuid, nodev, noexec, noatime; Btrfs may specify a relative
subvolume and exFAT/NTFS may specify four-digit octal fileMask and
directoryMask strings. Arbitrary fstab lines, shell fragments, migration
authorizations and unsupported options are rejected. More options require
review of their filesystem-specific semantics. UUIDs are normalized to
lowercase for ext4/Btrfs and uppercase for exFAT/NTFS.

At runtime, `storage_identities` maps reference names to filesystem UUIDs
or NFS server:/export strings. Do not commit actual private values or
pass this mapping to Nix. The public validator checks references without
resolving them; the runtime validator requires every reference to resolve
and rejects duplicate physical identities. No production Vault change
is needed for the disabled manifest.

`storage/fixtures/` contains synthetic examples only; never use these as
production registrations. The Python validator is shared implementation
infrastructure, not a provisioning tool. Run `python3 scripts/test-storage.py`
from the checkout. This initial step creates no directories, mounts,
services or cloud configuration on any host.

General-home backup exclusions are relative to the home directory; Backup
must always be excluded. No backup application is selected. The later
storage guard must validate actual mounted identity, not merely existence.

### Candidate planning (not provisioning)

`storage/fstab.py` renders validated resolved backends and plans a candidate
fstab in memory. Each owned entry has a preceding `# unified-storage: NAME`
marker. Unrelated lines are preserved; an unmanaged source/target conflict
requires explicit adoption or migration. An active owned mount cannot be
changed or removed by this planner. The future privileged caller must
cross-check distro findmnt parsing, resolve aliases and live identities,
verify ownership/ancestry and foreign units, revalidate state, stage and
verify the candidate, back up fstab, and manage systemd activation safely.
This module alone does none of those operations.

The provisional render policy uses nofail, a 30-second mount attempt
timeout, a 5-second block-device timeout, hard NFS, and x-systemd.automount
only for on-demand mounts. NTFS renders the explicit ntfs3 driver, pending
target support verification; no silent driver fallback. The timeouts,
driver, fsck policy and masks must be validated on the target before
activation. They are not guarantees of bounded I/O on an already-mounted
hard NFS share. No real mounts or fstab edits are performed by these tests.

Run `python3 scripts/test-storage-fstab.py -v` in the pinned development
shell on Linux (requires distro /usr/bin/systemd-escape).

### Protected disabled namespace

The desktop playbook imports `ansible/tasks/storage.yml` after Vault load.
The initial implementation creates only missing root-owned directories
(Storage 0755, disabled anchors 0555), after checking the selected local
host, passwd account, mount table, fstab and systemd units. Existing
directories with unexpected metadata, nonempty anchors, symlinks and
mount conflicts are refused rather than repaired. A separately mounted
home is allowed; autofs ancestry is refused. Check mode uses the same
read-only preflight. No fstab edits or mount operations occur in this
increment. Enabled backends are deliberately refused until the
transaction/activation and migration workflows are implemented.
The home owner can rename entries in their home; these permissions protect
against ordinary accidental writes, not a hostile local administrator.

Run `python3 scripts/test-storage-anchors.py -v` for disposable directory
fixtures. CI also checks the disabled namespace on its throwaway VM.
Do not deploy the incomplete feature branch to real machines.

### OneDrive (abraunegg)

The repository configuration file
`home/applications/onedrive-abraunegg/config` is a migration template for
the pinned 2.5.12 client. It uses `sync_dir = "~/Storage/OneDrive"` and
explicitly disables automatic resync and resync authorization. It is not
linked into the active configuration and does not start a monitor.
The existing Home Manager package and Oxford OneDrive web app are retained.

Before enabling the sync location on any host, inspect the current
`onedrive --display-config` output locally (do not publish account details),
the running monitor/service, existing sync root, pending changes and
account state. Back up the client configuration/database and local data,
stop the monitor, and obtain approval for the documented move/relink
procedure. Merge the template settings into the existing writable
`~/.config/onedrive/config` (or the actual client config directory) only
after the new real user-owned directory is provisioned and verified.
Preserve all other settings, account tokens, database and sync filters.
Do not start a sync against an empty replacement directory or automatically
invoke --resync. Use the pinned client's documented migration procedure
and verify remote/local consistency before resuming. The template is
not a migration or backup by itself.

Upstream: [OneDrive 2.5.12 config](https://github.com/abraunegg/onedrive/blob/v2.5.12/config)
and [usage](https://github.com/abraunegg/onedrive/blob/v2.5.12/docs/usage.md).

### Atomic fstab publication primitive (not yet connected to apply)

`storage/transaction.py` stages candidate bytes in the trusted fstab
directory, invokes a required validation callback, checks the reviewed
file identity/content for stale edits, retains a 0600 backup in a 0700
directory, preserves the original UID/GID/mode and atomically replaces
the file. A rollback must use the post-publication snapshot as its
expected state, so later administrator edits are not overwritten.
The helper is tested against disposable files only and does not reload
systemd or mount/unmount anything. The privileged caller must provide
serialization, trusted ancestry, mount-state revalidation, recovery
reporting (including errors after rename), and distro candidate
verification. Noncooperating external editors can race the last
comparison and rename. Extended metadata such as ACLs/xattrs has not
been validated; refuse unsupported metadata before live publication.

Local util-linux 2.39.3 returned exit 1 with
`unreachable on boot required source` for an absent synthetic UUID
even with nofail. A synthetic NFS entry verified successfully without
network access. Do not blanket-ignore findmnt errors; verify target
semantics and distinguish only specifically expected missing devices.
No actual /etc/fstab was modified.

Run `python3 scripts/test-storage-transaction.py -v`.
