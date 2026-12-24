# Unified storage setup (implementation and verification in progress)

**Do not enroll real storage yet.** The privileged path, encrypted enrollment,
reviewed migration and safe eject are implemented in the branch, but enabled
backend CI and real-host acceptance remain outstanding. The latest sections
below describe the current commands; earlier component descriptions record
implementation constraints. Nextcloud remains disabled.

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
  `mountPolicy` (default on-demand).
- `smb`: `sourceRef`, `credentialRef`, `smbVersion` (3.0 or 3.1.1), optional
  `mountPolicy` (default on-demand). SMB3 encryption required.
- `sshfs`: `sourceRef`, `credentialRef`, optional `mountPolicy` (default
  on-demand). Dedicated SSH key and verified host key required.
- `sync`: `client` (onedrive or nextcloud matching the location); enabling
  a manifest entry alone is not permission to migrate or start a client.
  Nextcloud is deferred: keep its backend list empty.

Mount backends may specify an optional `options` object with boolean
readOnly, nosuid, nodev, noexec, noatime; Btrfs may specify a relative
subvolume and exFAT/NTFS may specify four-digit octal fileMask and
directoryMask strings. Arbitrary fstab lines, shell fragments, migration
authorizations and unsupported options are rejected. More options require
review of their filesystem-specific semantics. UUIDs are normalized to
lowercase for ext4/Btrfs and uppercase for exFAT/NTFS.

At runtime, `storage_identities` maps reference names to filesystem UUIDs
or NFS, SMB and SSHFS endpoint strings. Authenticated network credentials
are stored separately in `storage_credentials` in the encrypted Vault. Do not commit actual private values or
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
read-only preflight. The anchor helper itself does not edit fstab or mount anything. The
privileged convergence helper now integrates it for enabled backends;
actual enabled-backend verification is pending. Explicitly
assigned local sync backends can provision a real user-owned private
sync root, either newly created or converted from an empty protected
anchor. Existing safe user-owned sync directories are preserved without
recursive metadata changes. Disabling a writable sync root refuses
rather than changing its ownership or deleting data; review migration
and cleanup separately.
The home owner can rename entries in their home; these permissions protect
against ordinary accidental writes, not a hostile local administrator.

Run `python3 scripts/test-storage-anchors.py -v` for disposable directory
fixtures. CI also checks the disabled namespace on its throwaway VM.
Do not deploy the incomplete feature branch to real machines.

### OneDrive (abraunegg)

The desktop-only `home/storage.nix` reads `storage/locations.json`.
The existing package declaration in productivity.nix and Oxford OneDrive
web app remain. On an assigned host the native Home Manager module
generates `$XDG_CONFIG_HOME/onedrive/config` from
`programs.onedrive.settings`: the absolute home-relative Storage/OneDrive
path, resync=false and resync_auth=false. There is no separate checked-in
client config, duplicate package or new monitor service. Unassigned hosts
receive no managed client configuration. No real backend is enabled.

Before enabling, inspect the existing client configuration, account,
monitor/service, sync root and pending changes locally. Back up the client
configuration/database and local data, stop the monitor, and obtain
separate approval for the pinned client's documented move/relink procedure.
Reconcile every existing non-secret setting with the native module before
replacing its config; do not commit account credentials or private settings.
Keep tokens, databases and sync filters in their original mutable client
state. If a setting cannot safely be made public, stop and review the
configuration design. Do not start a sync against an empty replacement
directory or automatically invoke --resync.

After the separately authorized migration, the real user-owned writable
sync directory must exist under the protected Storage root. Review the
generated config and move the backed-up unmanaged config out of its active
path manually. Only after verifying the migrated data and stopping the
client, record local approval in a regular user-owned 0600 file at
`$XDG_STATE_HOME/unified-storage/onedrive-migration-approved` (default
`~/.local/state/unified-storage/onedrive-migration-approved`). Its contents
are exactly two newline-terminated lines: the short host name and the
absolute OneDrive sync directory. This marker is an operator attestation,
not proof of successful cloud migration. Never commit it. The read-only
Home Manager pre-write guard refuses missing/mismatched approval, unsafe
paths, mount conflicts, protected placeholders and unmanaged or different
existing configs. It allows an identical prior store link; changed settings
require manual reconciliation. No activation code moves data, starts a
client or creates the sync root. Resume the existing monitor only after
checking remote/local consistency and verifying the actual client config.
For rollback, stop the monitor and restore the reviewed previous client
config/data and Home Manager generation; remove the local approval marker
if migration is undone. Do not enable or deploy until the reviewed
migration and verification gates pass.

Upstream: [OneDrive 2.5.12 config](https://github.com/abraunegg/onedrive/blob/v2.5.12/config)
and [usage](https://github.com/abraunegg/onedrive/blob/v2.5.12/docs/usage.md).

### Backup exclusion projection

Home Manager generates `$XDG_DATA_HOME/unified-storage/backup-exclusions.json`
(default `~/.local/share/unified-storage/backup-exclusions.json`) with schema
version 1, relativeTo=home and paths derived from each location's
backupExclude flag. It never traverses Storage. Backup is mandatory;
no backup tool consumes this file automatically. A future consumer must
explicitly apply these exclusions and verify source/destination identity
before copying or deleting data. The initial guard below is deliberately
limited; do not use it as a general backup integration yet.

### Atomic fstab publication primitive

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

### Read-only storage commands (initial implementation)

The desktop-only Home Manager package exposes `storage status` and
`storage require NAME [--read-only]`. The status command uses the kernel
mount table and, for resolved UUID registrations, distro lsblk metadata.
It never walks Storage or attempts to mount a location. It distinguishes
unconfigured, absent, automount armed, mounted expected source, wrong or
overlapping source, and identity unavailable. It reports sync roots as
unverified and does not probe accessibility on status.

The require command verifies resolved UUID ext4/exFAT/NTFS3 mounts. It checks exact target, filesystem type, unique UUID and
major/minor identity, rejects bind subdirectory roots, checks access by
directory descriptor and mount ID, then rechecks the mount table. It
requires write access unless --read-only is explicitly requested.
It never invokes mount, unmount, or a write probe. Vault references and NFS/SMB/SSHFS can be verified against the root-owned
runtime identity projection described below; absent or stale metadata
fails closed. Btrfs and sync roots still fail closed until their
verification interfaces are complete. Explicit administrator eject and
remount are provided by storage-control below. A mount can disappear or change after a check;
the caller must handle I/O failures. Even explicit access can race a
mount disappearing or block on a failing filesystem. No guarantee of
bounded I/O is made.

Run `python3 scripts/test-storage-status.py -v` for synthetic mount-table
and guard tests. No physical devices were used.

### Drive enrollment

`./scripts/storage-enroll discover` lists local partition metadata; keep
that output local. `./scripts/storage-enroll list` prints redacted scopes.
For example, preview an existing partition (replace the device path with
a locally verified selection):

```sh
./scripts/storage-enroll enroll Archive --internal --device /dev/sdX1 --public-uuid --dry-run
./scripts/storage-enroll enroll ExternalSSD --portable --device /dev/sdX1 --vault --dry-run
./scripts/storage-enroll unenroll Archive --dry-run
```

Public UUID publication requires explicit --public-uuid and confirmation
(or --yes); Vault mode is the default and uses the encrypted transaction
below. Both workflows recheck the selected partition,
mount and fstab state and probes the actual filesystem with blkid -p before
writing. If the account cannot read the device, --probe-with-sudo explicitly
allows a noninteractive sudo invocation of the read-only probe. It does not
run the entire helper as root. The helper rejects system/swap backing disks,
ambiguous topology, duplicate UUIDs, unsupported devices and foreign target
conflicts. Btrfs enrollment is refused until topology/subvolume verification
is available. Existing unambiguous fstab entries are identified as requiring
adoption or migration, not changed. The helper never mounts, formats, moves
data, edits fstab or commits/pushes. Public registration is written atomically
with a stale-state check; a noncooperating editor can still race the final
comparison and rename. Unenrollment removes block registrations and retains the logical name as
disabled; all affected hosts require review
and safe cleanup. Encrypted Vault publication and interactive device selection are now implemented; see the later setup sections. Do not deploy the incomplete
feature branch.

Run `python3 scripts/test-storage-enroll.py -v` for synthetic tests.

### Explicit fstab adoption/migration candidate

`storage/migration.py` adds a pure candidate preview and approval check
for a single existing unambiguous source. Adoption retains the exact
original fstab line and comments, including a recognized alias; it
refuses policy differences instead of silently changing an active mount.
Migration changes only the selected entry and refuses active old/new
mounts, overlapping targets, system paths, bind/loop entries and Btrfs
topology. The approval digest binds the exact original and candidate
fstab bytes and observed mount targets; stale approvals are rejected.

The separate inactive-only executor below uses this preview. The operator
must stop consumers and review dependent services before execution.
Run `python3 scripts/test-storage-migration.py -v` for synthetic tests.

## Network shares: NFS, SMB and SSHFS

See [network storage setup](storage-network.md) for the exact public
manifest schema, encrypted Vault entries, server prerequisites, security
policy, setup sequence, rotation and troubleshooting. The three protocol
renderers, credential validation, credential publication and mount
activation are connected through Ansible. Runtime inputs are validated
in a read-only, no-log preflight.
Do not enable real shares until that implementation and its verification
are complete. Nextcloud is explicitly deferred.

### Runtime identity verification

`storage/runtime_identity.py` defines a minimal non-secret projection
for the selected host, bound to the SHA-256 of the public manifest.
It contains only resolved endpoint strings and UUIDs for references,
never credentials, and is intended for a root-owned 0644
`/etc/unified-storage/identities.json` in a non-user-writable directory.
The values are locally visible, like fstab and mountinfo; do not commit
the file. The reader refuses stale, mismatched, insecure or malformed
metadata. If absent, referenced sources remain unverified. Ansible
publishes the projection after successful activation.

The status/require commands now compare the exact mounted network
source and filesystem type (NFS/NFS4, CIFS/SMB3, fuse.sshfs) against
that projection, rejecting autofs-only and wrong/overlapping mounts.
They conservatively reject non-root mountinfo roots and server
aliases/referrals that do not match the configured source. Access
checks still have a race with disconnect and can block on a failed
network filesystem. No mount is attempted by status.

### Credential bundle staging

`storage/credential_store.py` implements publication of a new complete
0600 credential bundle in a trusted 0700 directory, with check mode,
idempotence, and refusal of foreign or different existing files. It
does not rotate or remove existing credentials. SSHFS keys are checked
using distro ssh-keygen on anonymous Linux memory files (no persistent
plaintext test file); host-key trust must still be established by the
operator. The Ansible preflight passes runtime identity and credential
mappings via stdin under no_log, validates the selected host and renders
the candidate in memory, without writing credentials or mounting.
The publication primitive is connected to the initial privileged transaction. Run `python3 -B scripts/test-storage-credentials.py -v`
for disposable fixtures including a generated test-only SSH key.

### Mount activation orchestration

`storage/activation.py` checks generated systemd unit ownership, source,
target, filesystem and required mount options, refuses native/overridden
units, starts only the automount trigger for on-demand policy, and starts
only the mount unit for always policy. It does not restart unchanged
active units. It records attempted units for rollback; rollback stops
only those units, never forces an unmount, and refuses automatic recovery
if an automount has been accessed. The privileged caller must coordinate
the fstab transaction, credential/runtime identity publication, safe
anchors, locking and recovery. Distro generator option representation
and actual mount/stop behavior still need target verification. Run
`python3 -B scripts/test-storage-activation.py -v` for mocked tests.

### Network fstab and activation transaction

`storage/network_transaction.py` composes candidate publication and
reviewed unit activation with stale-state checks, a read-only check
mode, and rollback that stops only attempted units and restores the
reviewed fstab snapshot. It retains the candidate if safe rollback
cannot be verified (for example, a busy mount or subsequent administrator
edit). Credential/runtime metadata publication, safe anchors, locking,
package installation and full privileged preflight remain the caller's
responsibility; the privileged convergence helper now invokes it. Run
`python3 -B scripts/test-storage-network-transaction.py -v` for disposable
fstab and mocked systemd tests.

### Privileged convergence (initial integration)

Ansible now validates runtime input, selects distro packages and invokes
`storage/provision.py` for fresh NFS/SMB/SSHFS and ext4/exFAT/NTFS registrations.
It refuses existing managed entry changes/removal, foreign entries and
unsupported Btrfs. It publishes protected anchors and private credential
bundles before the fstab transaction, then publishes runtime identity
metadata after activation. A failed apply can leave safe anchors or private
credential bundles for review; never remove them while a mount might use
them. Check mode performs structural preflight without creating anchors;
full distro candidate verification occurs after protected anchor creation.
Absent optional UUIDs are parsed in the complete candidate, then only those
entries are omitted from the distro verification pass. This behavior and
actual systemd activation require disposable VM validation before real use.
No real storage has been enrolled; do not deploy enabled examples yet.

### Vault-backed drive enrollment

Use the pinned development shell and `./scripts/storage-enroll enroll NAME --internal --vault --dry-run` (or --portable). Select the partition interactively or pass --device. After reviewing the preview, omit --dry-run and confirm. The helper uses ansible-vault view/encrypt, with the existing ~/.ansible/vault_pass or ANSIBLE_VAULT_PASSWORD_FILE, optional --vault-password-file, otherwise an interactive password prompt. Plaintext YAML is parsed in memory only. The encrypted candidate is roundtrip-validated and published before the manifest; unrelated YAML values are preserved, but formatting/comments may change. Review only encrypted ciphertext and the public manifest. If interrupted between renames, an unused Vault reference may remain; inspect locally and reconcile before retrying. Never commit a decrypted file. Vault-backed unenrollment retains unused identities until all hosts are cleaned up; see the reviewed cleanup section. Do not deploy real registrations until the acceptance gate passes.

### Safe eject and remount

From a trusted checkout on the selected personal host, close all files,
terminals, backup jobs and other consumers. Use
`sudo ./scripts/storage-control eject ExternalSSD` and confirm. The helper
verifies the manifest, runtime identity and owned fstab entry, stops the
automount trigger first and then stops only the intended mount normally.
If busy or identity is wrong, stop and inspect local state; never force
or lazy unmount. It does not power off the device. Check all partitions
of the physical drive before disconnecting. After reconnect, run
`sudo ./scripts/storage-control remount ExternalSSD` to rearm or start
the reviewed unit. On-demand policy does not access the target. The
helper is local administrator-only; no new sudoers policy is installed.
Unenrollment removes the public registration only; retain encrypted
identity references until all affected hosts have safely removed their
owned entries. The reviewed inactive cleanup workflow is described below.

### Reviewed migration and inactive cleanup

For a registered source with an existing fstab entry, close consumers and
stop the old mount/automount normally. Never move data or force unmount.
Use `./scripts/apply HOST --check --diff -e storage_migration_name=NAME`.
The redacted preview reports old/new targets and an approval digest.
After reviewing, use `./scripts/apply HOST --skip-system-upgrade -e storage_migration_name=NAME -e storage_migration_approval=DIGEST`.
The digest binds the original/candidate fstab and observed mount targets;
changes invalidate it. This initial executor requires all Storage mounts
inactive and an exact canonical entry for adoption. Alias or policy
reconciliation requires separate administrator review. The transaction
backs up fstab and restores it when safe; inspect partial state if rollback
fails. No automatic unmount or data relocation occurs.

For removal, eject while the registration is still present, then unenroll
or disable it and distribute the reviewed manifest. With all Storage units
inactive, run `sudo ./scripts/storage-control cleanup NAME` and confirm.
Only the inactive owned fstab entry is removed, with backup and reload.
Anchors and data are retained. Review unused root-only credential bundles
and encrypted identity references separately after all affected hosts are
cleaned up; never remove a credential still used by any mount. Reapply to
refresh runtime metadata. These paths remain subject to CI and live gates.


## Enrollment readiness and staged rollout

The following sequence is the intended runbook **after** the verification
gate passes and live enrollment is separately authorized. Do not use it
against real data before then.

1. On a trusted checkout, finish formatting and run `./scripts/check`.
   Review the latest focused, encrypted Vault CLI, enabled-backend and
   full Kubuntu CI jobs. No failed or unverified required check may be
   treated as passed.
2. Collect read-only host inventory: `hostname -s`, `id`,
   `lsblk --json --paths --output NAME,TYPE,FSTYPE,UUID,SIZE,MOUNTPOINTS`,
   `findmnt --fstab`, `findmnt --kernel`, `systemctl --version`,
   `findmnt --version`. Keep private endpoints and UUIDs local. Inspect
   existing mounts, udisks behavior, backup jobs and OneDrive state.
3. Register one noncritical source first. For drives, preview
   `./scripts/storage-enroll enroll NAME --portable --vault --dry-run`
   (use --internal for a host-local drive); select the verified partition.
   For network shares follow [storage-network.md](storage-network.md).
   Review the manifest and encrypted Vault ciphertext before committing.
4. Distribute the reviewed configuration. Run
   `./scripts/apply HOST --check --diff` and resolve any conflicts.
   Use the separate migration preview/approval if needed. Then run
   `./scripts/apply HOST --skip-system-upgrade` only with live authorization.
5. Verify `storage status` without accessing all targets. For a selected
   on-demand mount, deliberately access it only after checking server or
   device availability, then use `storage require NAME` (or --read-only).
   Confirm source, permissions, no writable fallback, no duplicate KDE
   mount and correct behavior after disconnect/reconnect. Test safe eject
   and rollback before enrolling valuable data.
6. Repeat on other assigned hosts only after the first host passes. Do
   not enable OneDrive until its separate migration is reviewed; leave
   Nextcloud disabled.

Remaining limitations: Btrfs topology/subvolume verification is not
implemented; credential rotation requires manual reviewed cleanup;
active/alias adoption requires manual reconciliation; physical boot,
hotplug, network connectivity, KDE interaction and live recovery have not
been verified. The initial implementation supports ext4, exFAT and NTFS3
subject to actual target support. No formatting or partitioning command
is part of enrollment.
