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
