# PLAN.md — Unified personal storage namespace

## Status and scope

- Base branch: `kubuntu`
- Base commit: `d7f837f1fe18c6c5378b263fdad2256bd0016a96`
- Feature branch: `feat/unified-storage`
- Owner authorized creating this feature branch and replacing its inherited root `PLAN.md`. This is a planning-only commit; implementation, merge, live deployment, device enrollment and Vault edits are not yet authorized.
- Scope: `workstation-orcrb`, `laptop-xps`, `laptop-xps-2in1`. Explicitly exclude `bmrc-hpc` and its rootless storage/runtime.
- Preserve the Kubuntu/Ansible/Home Manager ownership boundary, existing deployment sequence and `flake.lock`.

## 1. Requirements and decisions

### Owner-confirmed requirements

Use real directories and direct mount targets in a flat, case-sensitive logical namespace under the personal account's home directory:

```text
~/Storage/
├── NAS/
├── Research/
├── OneDrive/
├── Nextcloud/
├── Archive/
├── Backup/
└── ExternalSSD/
```

- NAS is one NFS mount. Research is a separate network share; its actual protocol and endpoint are not yet known.
- OneDrive and Nextcloud are local synchronized directories, not remote FUSE mounts. Preserve existing clients where available and use Home Manager for user-space integration otherwise.
- Archive and Backup have host-specific backends and availability. Internal disks, network shares and designated portable drives may be mounted directly at their logical paths.
- Ansible owns privileged mounts and their protected anchors. Home Manager owns user-space integration. Retain `/mnt` for temporary administration and distro udisks2/Plasma handling of arbitrary removable media.
- Mount on first access, tolerate expected absence and fail closed instead of writing to the underlying home filesystem.
- Enroll portable drives by filesystem UUID. Register each UUID once, globally across all three personal hosts, with optional explicit host restrictions. Support multiple named portable drives and optional Vault-backed identities.
- Create a dedicated helper script for drive enrollment, not merely a manual runbook.
- Define explicit backup exclusions and destination guards without selecting or deploying a backup application.

### Proposed defaults (verify during implementation; not independently confirmed)

- Keep protected placeholders for the seven canonical names on all three hosts; allow additional named drives. Ansible owns the namespace root; cloud directories are user-writable when enabled.
- Prefer a single public manifest, native systemd mount/automount units, and a single read-only storage status/guard interface. Provide a Dolphin Places shortcut to Storage if supported without overwriting mutable bookmarks.
- Support ext4, Btrfs, exFAT and NTFS after validating distro support and filesystem-specific permissions. LUKS unlocking, multi-device filesystems and unusual filesystem layouts are out of scope unless separately approved.
- Research supports a configurable network backend; implement NFS first. Confirm whether SMB/CIFS or SSHFS is actually needed before adding those backends, especially SSHFS authentication/lifecycle. Do not silently substitute protocols or introduce unnecessary dependencies.
- Default general-home-backup exclusions cover all seven locations and additional enrolled drives; exceptions are explicit. Exclusion is not evidence that the underlying data is backed up.
- Cloud client authentication remains interactive. Do not replace a working client or enable an additional competing sync process.

## 2. Repository findings

- [AGENTS.md](AGENTS.md) requires Kubuntu ownership of the system runtime, scoped Ansible provisioning, explicit Home Manager imports, pinned dependencies, runtime-only secret retrieval and live hardware verification. Bitwarden is the authority for new application credentials; the existing encrypted Ansible Vault is an explicitly permitted provisioning exception including future NAS provisioning.
- [ansible/inventory/hosts.yml](ansible/inventory/hosts.yml) contains the three local desktop targets; [flake.nix](flake.nix) composes each with [home/common.nix](home/common.nix) and its host module. The common home is currently `/home/jonas`. Resolve and verify the actual account home and UID/GID on target rather than assuming UID 1000.
- [ansible/tasks/network-shares.yml](ansible/tasks/network-shares.yml) is a disabled, unimported NFS/SMB prototype using `/mnt/nas/*`, hard-coded unit names, NFS soft/intr options and hard-coded SMB UID/GID. [ansible/group_vars/all/network-shares.yml](ansible/group_vars/all/network-shares.yml) and [ansible/group_vars/all/vars.yml](ansible/group_vars/all/vars.yml) duplicate commented examples. [home/network-shares.nix](home/network-shares.nix) and `home/common.nix` contain disabled legacy symlink examples. Replace the obsolete prototype and references, not reactivate it.
- [home/applications/productivity.nix](home/applications/productivity.nix) already enables `programs.onedrive.enable = true` through the common applications import. [home/applications/web-apps.nix](home/applications/web-apps.nix) separately defines an Oxford OneDrive web app; it is not a local sync client. Preserve both existing integrations as appropriate. Actual local sync path, authentication, monitor service and data are unverified. [home/terminal/rclone.nix](home/terminal/rclone.nix) enables rclone but declares no remote or sync job. No Nextcloud sync configuration was identified.
- [ansible/site.yml](ansible/site.yml) loads the encrypted Vault or a CI fixture at runtime via `ansible_vault_file`. [scripts/apply](scripts/apply) handles Vault password options, runs Ansible before Home Manager and treats `--check` as simulation only. [docs/vault.md](docs/vault.md) documents the existing encrypted Vault and no-production-secret CI. Do not decrypt Vault data into Git or the Nix store.
- [home/terminal/aliases.nix](home/terminal/aliases.nix) defines `rsync-copy` and `rsync-mirror` (the latter uses `--delete`); no central backup tool/exclusion configuration was identified. Preserve generic aliases and document that they are not storage-aware.
- [scripts/check-static](scripts/check-static), [scripts/check](scripts/check), [scripts/check-kubuntu](scripts/check-kubuntu), [scripts/test-deployment.py](scripts/test-deployment.py), and [.github/workflows/lts-integration.yml](.github/workflows/lts-integration.yml) provide the supported validation paths. The integration workflow uses a separate inventory and synthetic Vault values. Do not revive the deprecated snapshot diagnostics.
- The previous root plan is tracked despite its ignore rule. Replace it on this feature branch only.

## 3. Shared declarative model

Introduce a small, versioned, public manifest (proposed `storage/locations.json`) parsed by Ansible and Home Manager, and by the enrollment helper. JSON is a candidate because Nix and Python have native parsers and Ansible can load it without adding a parser dependency. Keep the final format simple and document it; avoid a second independent inventory of storage names.

Separate logical definitions, host availability, and physical identities. Illustrative shape (not actual configuration or a fixed schema):

```json
{
  "version": 1,
  "locations": {
    "NAS": {"kind": "network", "protocol": "nfs", "hosts": [], "sourceRef": "nas", "backupExclude": true},
    "Research": {"kind": "network", "hosts": [], "sourceRef": "research", "backupExclude": true},
    "OneDrive": {"kind": "sync", "client": "onedrive", "hosts": ["workstation-orcrb", "laptop-xps", "laptop-xps-2in1"], "backupExclude": true},
    "Nextcloud": {"kind": "sync", "client": "nextcloud", "hosts": [], "backupExclude": true},
    "Archive": {"kind": "host-specific", "hosts": [], "backupExclude": true},
    "Backup": {"kind": "host-specific", "hosts": [], "backupExclude": true},
    "ExternalSSD": {"kind": "portable", "hosts": "all-personal", "identityRef": "external-ssd", "backupExclude": true}
  }
}
```

Use a clear disabled/unconfigured state for missing real values, distinct from an enrolled drive that is simply disconnected. The example deliberately contains no actual device UUIDs, endpoints or invented assignments. Define per-host overrides for Archive/Backup and other locations only when necessary. If a location is explicitly enabled, incomplete or invalid source configuration must fail with an actionable diagnostic, not silently fall back. Public portable registrations may use a literal UUID or a Vault reference, exactly one, with a filesystem type and approved mount options. A portable entry without a host restriction applies to all personal hosts; no duplicate host-specific UUID entries.

Validate schema, safe single-component names (reject slash, dot components, traversal, control characters, case collisions and reserved names), allowed host IDs, backend-specific options, duplicate paths and resolved UUIDs, conflicting sources, and unsupported filesystem types. No arbitrary shell fragments or unconstrained unit text from data. Keep public references and resolved secrets separate; Nix reads only the public manifest. Provide a synthetic manifest/identity fixture for tests. Verify the manifest is included in flake source evaluation and works with the existing path-based apply.

## 4. Privileged provisioning

Create focused tasks, proposed `ansible/tasks/storage.yml`, with narrowly scoped templates under `ansible/templates/`. Import from the desktop baseline in `ansible/site.yml` after Vault variables are loaded. Keep check-mode and idempotence behavior explicit.

1. Discover the account via passwd/getent and verify the home, UID/GID and local target. Resolve logical paths to absolute paths. Reject symlinks, unexpected file types, unsafe ancestry, overlapping mounts, pre-existing nonempty anchors and foreign mount/fstab/unit conflicts. Never recursively chown, chmod, move or delete user data. Do not follow symlinks during privileged provisioning. Account for the fact that the home directory itself is user-controlled; protect against ordinary accidental writes, not a hostile sudo-capable user. Audit races and document the trust boundary.
2. Provision the namespace root and unmounted anchors root-owned and non-user-writable (proposed root 0755, mount anchors 0555). Enabled local sync directories are real user-owned writable directories; disabled locations remain protected. Never chmod/chown through an active mount or automount, or mask existing contents. Check mount tables before touching metadata; require an explicit migration when the existing state is ambiguous. Ensure `--home-only` cannot create writable substitutes for absent privileged anchors.
3. Render native systemd .mount/.automount units using `systemd-escape --path --suffix=mount` and the matching automount suffix, not guessed unit names. Verify correct escaping and dependencies, including a home that is itself a mount. Start/enable only the automount triggers for on-demand entries. Use distro tools/packages and install only dependencies needed by enabled backends. Avoid changing unrelated fstab, udev, udisks, Plasma or network settings.
4. For NFS use one direct NAS mount, plus a separate Research mount if confirmed NFS. Verify server/export, NFS version, permissions, network dependencies and mount attempt timeouts. Avoid the old soft/intr defaults; prefer normal hard NFS semantics for data integrity unless an explicitly reviewed workload requires otherwise. Boot must not require NAS availability. Distinguish bounded initial mount attempts from potentially blocking I/O on an already mounted hard NFS share after network loss. Do not promise bounded I/O or silently fall back to local storage.
5. For block devices use stable filesystem UUIDs (not /dev/sdX or mutable labels). Verify actual device dependency/timeout behavior on the target systemd version. Handle absent devices without boot delay; reconnect and retry on access. Preserve native filesystem ownership for ext4/Btrfs; apply verified UID/GID and restrictive masks only for filesystems that require mount-time ownership, e.g. exFAT/NTFS. Verify Btrfs subvolume selection where relevant; reject ambiguous/multi-device or unsupported configurations. Consider nosuid/nodev and noexec only as appropriate for the workload; do not silently make research software unusable.
6. Ensure enrolled drives do not race with KDE/udisks automount. Prefer a per-device mechanism, verify whether systemd registration already suffices, and add narrowly scoped rules only if proven necessary. Never disable ordinary removable-device handling globally. Test hotplug, reconnect, mount on access and safe eject. Do not force/lazy unmount or power off devices with active users.
7. For SMB only if required, use scoped root-only credential files and no-log/no-diff provisioning; never embed passwords in unit text, command arguments, or Nix. Verify whether persistent root-only credentials are necessary for unattended automount and document their lifetime/cleanup. SSHFS, if needed, requires an explicit design for system-vs-user ownership and credentials; do not assume the existing SSH key can safely be reused by root.
8. Track only feature-owned artifacts; compare effective configuration before reloading systemd. Avoid restarting mounted filesystems during routine applies. Changes to live sources, disabling and unenrollment must stop with a clear migration/eject instruction when busy, and remove only the known managed unit/rule after safe unmount. Never remove an anchor containing data. Keep check mode read-only and avoid triggering automount during diagnostics. Use non-triggering mount-table inspection and validate rendered units before activation.

## 5. Portable-drive enrollment helper (required deliverable)

Implement an executable repository helper `scripts/storage-enroll` (Python standard library or a small shell wrapper with a testable core; prefer Python for structured JSON and validation). It is invoked locally from a trusted checkout. It edits configuration, not disks, and does not run the full apply implicitly. Integrate with the existing dev shell and Vault password handling; no new task runner.

Proposed interface:

```sh
./scripts/storage-enroll discover
./scripts/storage-enroll enroll ExternalSSD
./scripts/storage-enroll enroll Fieldwork --device /dev/sdX1 --vault
./scripts/storage-enroll enroll Photography --device /dev/sdY1 --public-uuid
./scripts/storage-enroll list
./scripts/storage-enroll unenroll Fieldwork
```

The example device paths are selection inputs only; never persist them. Exact CLI syntax may be refined; support help, preview/dry-run and explicit confirmation. Default host scope is all three personal machines; optionally accept a validated host allowlist. Enrollment must work for multiple logical names and require no manual per-host duplication.

- Discover via distro `lsblk --json`, `blkid` and mount-table information; present filesystem UUID, type, label, size, transport and current mount state. Discovery is read-only. Require an unambiguous existing filesystem partition, explicit selection and confirmation. Resolve the real device again immediately before writing registration; reject root/boot/home/system/swap backing devices (including parent/mapper chains), ambiguous or duplicate UUIDs, conflicting logical names, unsupported filesystem types and foreign/busy mounts that need migration. Never format, partition, unlock, relabel, wipe or write to the selected filesystem.
- Show a redacted registration preview: name, target, filesystem, host scope and identity storage mode. For a public repository recommend Vault mode when privacy is desired, with an explicit plaintext UUID option. UUIDs are identifiers, not credentials; serial numbers are unnecessary and should not be committed. Do not echo private identifiers into logs/diffs or command arguments in Vault mode.
- Write the shared manifest atomically with a concurrency/stale-state check; refuse unrelated edits or overwrites. For Vault mode reuse `ansible/vault/secrets.vault` and its existing password handling, using a stable logical reference. Design a safe encrypted edit transaction (e.g. `ansible-vault edit` with a trusted editor workflow); do not create decrypted copies in the checkout, pass secrets via arguments, or persist plaintext temporary files. Use restrictive ephemeral files only if necessary, with cleanup on failure/interruption. Validate both manifest and Vault changes before publishing; avoid half-registration, preserve unrelated Vault keys, and document recovery if interrupted. Never commit or push automatically.
- Re-enrolling the identical device/name/options is a no-op. Replacement with a different UUID requires an explicit, reviewed replacement operation and a safe unmount; never implicitly reassign a name. Unenroll removes only registration/configuration after confirmation; it never deletes data. Keep an audit of which hosts still need apply and safe cleanup; a disconnected host does not magically receive changes.
- After enrollment, print review/commit and deployment instructions: inspect redacted diff, commit the manifest and optional encrypted ciphertext, distribute the change, then run `./scripts/apply HOST --check --diff` and `./scripts/apply HOST --skip-system-upgrade` on each personal machine. Verify the same physical drive appears at the same path on each. Do not require plugging it into every host to register it.
- Test interactive selection, noninteractive preview, duplicate UUIDs, system disk rejection, invalid names/hosts, missing/ambiguous devices, stale device identity, unchanged re-enrollment, Vault failures, interrupted writes, and unenrollment without data loss using fixtures and mocked commands. Never run destructive tests on actual devices.

## 6. User-space integration and cloud migration

Add `home/storage.nix` (or a small `home/storage/` module) to the common desktop composition only; remove obsolete NAS symlink examples and leave HPC unchanged. Read public manifest data to expose paths, status helpers and backup policy; do not create mount anchors or use home.file symlinks for the actual storage directories.

- Inspect pinned Home Manager OneDrive module at revision `b477e688fdb29844e805cc87dd2417875fbdb853` and the pinned client documentation. Preserve the existing `programs.onedrive.enable` configuration, avoid duplicate package/service ownership, and use the supported option/configuration for the local sync directory if available. Confirm the existing sync root, account state, monitor service and client migration requirements on each host. Do not automatically start a new sync against an empty directory or move existing data.
- For Nextcloud discover existing client, account and sync root first. If absent and explicitly enabled, choose a compatible client under the existing distro/Nix ownership rules; verify pinned options and live desktop integration. Use the supported account/sync-root setup, preserve writable client state and authenticate manually. Do not use a Nix-built Qt plugin in distro Plasma, commit tokens, or automate account login. If no safe declarative path option exists, document the manual setup instead of rewriting mutable config.
- Migration runbook: inventory and back up existing local sync data/config, stop the relevant sync service/client, confirm no pending changes, use the client's documented move/relink/resync procedure with owner approval, compare files and remote state, then resume and verify. No automatic deletion, mass resync or migration in activation. Keep old data until verification and rollback are complete.
- Provide a read-only `storage status` command distinguishing unconfigured, absent, automount armed, mounted expected source, wrong source and inaccessible. Avoid triggering all network mounts from status, login, shell prompt or Home Manager activation.
- Provide `storage require NAME` (with optional explicit mount attempt) for future storage-dependent scripts. Verify the actual filesystem and exact target, expected UUID or normalized network source and filesystem type, not just directory existence or an autofs entry. For vaulted identities, use a minimal Ansible-provisioned non-secret runtime identity/verification interface; never expose credentials or decrypted Vault content to Nix. If UUID privacy requires root-only metadata, design a narrowly scoped verification mechanism rather than leaking it or granting broad sudo. Verify ordinary-user access and expected writeability without destructive probing; explain the remaining race if media disappears after the check.
- Provide safe eject instructions and preferably a `storage eject NAME` helper using distro/systemd operations with explicit authorization where required. Stop the automount trigger before unmounting to avoid immediate retrigger, refuse busy mounts, report failures and rearm safely for later use. Verify interaction with Plasma and reconnect; never force removal.
- If feasible, add a single Storage Dolphin Places entry via a supported, non-destructive mechanism; preserve user bookmarks and distro Dolphin ownership. Do not require a graphical session for shell tools.

## 7. Backup policy

Generate a documented, machine-readable exclusion list and, if useful, a plain-text path list for future backup consumers. Default: exclude NAS, Research, OneDrive, Nextcloud, Archive, Backup and all enrolled portable drives from general home backups. Always exclude Backup from recursive source selection. Allow explicit per-location exceptions with a documented separate backup policy; cloud sync is not backup. Avoid walking automount points merely to generate exclusions.

No new backup scheduler, repository, Borg/Restic service or destructive sync job. Document that generic rsync aliases are unchanged and that `--delete` requires source and destination validation. Future backup tools must apply the exclusion list explicitly and use the storage guard for both source and destination, verify expected mount identity after any mount attempt, and fail closed on absence or mismatch. Exclusions alone do not prevent writes to an unmounted destination. A preflight guard cannot guarantee the drive stays connected; design future jobs to handle I/O errors and avoid destructive operations after a failed check.

## 8. Implementation sequence and expected files

| Phase | Expected changes |
| --- | --- |
| 0. Discovery | Read-only host inventory and upstream version verification; establish actual sources, clients and existing data/mounts |
| 1. Manifest | `storage/locations.json`, schema/validation, fixture and documented host defaults |
| 2. Ansible | `ansible/tasks/storage.yml`, templates, `ansible/site.yml`, scoped inventory integration, remove obsolete disabled NAS examples |
| 3. Enrollment | `scripts/storage-enroll`, helper tests, encrypted/public identity workflow |
| 4. User integration | `home/storage.nix`, `home/common.nix`, targeted OneDrive/Nextcloud integration, status/require/eject helpers, exclusion policy |
| 5. Documentation and validation | `docs/storage.md`, `docs/vault.md`, architecture/validation notes, README, static tests and CI fixtures |
| 6. Live acceptance | Separately authorized deployment on a test host, then remaining personal hosts |

Keep changes minimal and explicit; paths above are proposed, not pre-existing. No new dependency or lock update without justification. Do not edit the production Vault during implementation without the owner's separate authorization and trusted local access. Keep the feature branch free of real network endpoints or hardware identifiers unless explicitly approved for publication.

## 9. Verification gates

### Source and static/build verification

- Inspect the actual target systemd, util-linux, udisks2, NFS client and supported filesystem tools; verify upstream semantics for automount/device timeouts, escaped units, network dependencies, and eject/rearm behavior. Inspect pinned Home Manager and cloud clients before selecting options.
- Add focused tests (e.g. `scripts/test-storage.py`, `scripts/test-storage-enroll.py`) to `scripts/check-static`; cover schema, host selection, safe paths, fixture identities, generated unit names/options, secret redaction, check mode, non-triggering status, wrong source and autofs-only guard rejection. Use synthetic values only.
- Exercise Ansible with the existing integration inventory and synthetic `ansible_vault_file`; make storage fixture inputs explicit so CI does not attempt production mounts. Test enabled/disabled cases without requiring a real NAS or portable drive. Add disposable loopback filesystem or isolated VM tests where feasible; do not assume generic CI can mount filesystems. Verify unit syntax with systemd-analyze verify in an appropriate environment.
- Run `git diff --check`, `nix fmt -- --ci`, `./scripts/check` (includes shell/static, YAML, Ansible lint/syntax and Nix flake checks), targeted storage tests, and host-scope assertions. Preserve `flake.lock`; confirm HPC has no storage module, units, packages or changes. Report all unrun checks.

### Live acceptance (after separate authorization)

| Scenario | Expected result |
| --- | --- |
| Fresh host, no NAS or portable drive | Boot/login succeeds; protected placeholders; no writes to root filesystem via unavailable paths |
| NAS and Research reachable | Access triggers correct direct network mount; permissions and actual source verified |
| Network unavailable before access | Bounded mount attempt as configured; no writable fallback; no boot dependency |
| Network loss after mount | Behavior documented for hard NFS; no false success or fallback; recovery verified |
| Enrolled drive absent/present/reconnected | Same logical path and expected UUID; access works after reconnect; no duplicate KDE mount |
| Same enrolled drive on all three hosts | One global registration; same name and UUID, correct per-filesystem access |
| Arbitrary USB device | Default Kubuntu/udisks2 automount unchanged; /mnt remains usable |
| Wrong UUID, foreign mount, symlink or nonempty anchor | Provisioning/guard refuses safely; existing data untouched |
| Safe eject and busy drive | Clean unmount/rearm; busy drive rejected without force |
| Cloud migration | Existing account/client state retained; actual local sync and remote consistency verified |
| Backup guard | Absent, wrong or autofs-only source rejected; correct source accepted; exclusions explicit |
| Repeat apply / check mode / home-only | Convergent, no unexpected restarts, no writes in check mode, no writable substitute in home-only |
| Reboot, suspend/resume and fresh login | No new failures or boot delays; expected mount and desktop behavior |

Use `findmnt`, `lsblk`, `systemctl status`, `journalctl`, normal-user access tests and `./scripts/check-kubuntu` on real hosts. Test with disposable data and a noncritical drive before using real research/backup media. Run full apply twice and expect no changes on the second run within the existing apt cache interval. CI and mocks cannot certify physical hotplug, network outage behavior, or live cloud sync.

## 10. Open inputs and rollback

Before enabling real mounts, obtain NAS NFS export and version, Research protocol/source and authentication requirements, Archive/Backup per-host backend assignments, actual filesystem UUID/type and ownership requirements, current cloud sync roots/client state, and any existing mount/fstab/udisks rules. Collect these on trusted hosts; use Vault references or local configuration for private values. Confirm the proposed defaults above where they affect real data. A plan and disabled schema can proceed without guessing any of these inputs; enabling a location cannot.

Rollback is split by ownership: stop sync clients and restore previous client configuration/data paths using the documented migration rollback; safely stop feature-owned automounts, unmount only after confirming no users, and remove only feature-managed units/rules/credentials after review. Preserve all data and unrelated mounts. Restore previous Home Manager generation as needed; it does not revert Ansible/systemd changes. Revert manifest/registration changes and restore prior encrypted Vault ciphertext if applicable, then apply the reviewed prior configuration. Never delete nonempty anchors or force unmount. Verify ordinary USB handling, old paths and client state before declaring rollback complete.

Review final diff and test evidence, record unresolved limitations and obtain separate approval before implementation, live deployment or merge.
