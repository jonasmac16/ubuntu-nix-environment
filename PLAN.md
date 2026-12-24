# PLAN.md — Unified personal storage namespace

## Status and scope

- Base branch: `kubuntu`
- Base commit: `d7f837f1fe18c6c5378b263fdad2256bd0016a96`
- Feature branch: `feat/unified-storage`
- Owner authorized creating this feature branch and replacing its inherited root `PLAN.md`. Owner subsequently approved revising the plan to use Ansible-managed fstab, internal-drive enrollment, selectable mount policies and safe adoption/migration of existing fstab entries. This remains planning-only; implementation, merge, live deployment, device enrollment and Vault edits are not yet authorized.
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
- Use Ansible-managed `/etc/fstab` entries as the single persistent authority for enrolled internal/portable filesystems and privileged NFS/SMB mounts; systemd generates the mount/automount units. Standalone Home Manager on Kubuntu does not own privileged mounts or NixOS `fileSystems` options.
- Support `always` (mount at boot, remain mounted during normal operation) and `on-demand` (mount on first access). Default internal drives to `always`, portable and network mounts to `on-demand`; allow explicit overrides. Nonessential missing devices must not block boot. Fail closed instead of writing to the underlying home filesystem.
- Enroll portable drives by filesystem UUID. Register each UUID once, globally across all three personal hosts, with optional explicit host restrictions. Support multiple named portable drives and optional Vault-backed identities.
- Create one dedicated helper script for both internal and portable drive enrollment, not merely a manual runbook. Internal registrations default to the current personal host; portable registrations default to all three. Support optional Vault-backed UUIDs for both.
- Detect existing fstab entries and offer explicit adoption or controlled mountpoint migration. Preserve unrelated entries and appropriate existing filesystem options; never silently create duplicate mounts or relocate an active filesystem.
- Define explicit backup exclusions and destination guards without selecting or deploying a backup application.

### Proposed defaults (verify during implementation; not independently confirmed)

- Keep protected placeholders for the seven canonical names on all three hosts; allow additional named drives. Ansible owns the namespace root; cloud directories are user-writable when enabled.
- Prefer a single public manifest and Ansible-managed fstab entries (using `ansible.posix.mount` if its available version and semantics are suitable), with systemd's fstab generator and a single read-only storage status/guard interface. Provide a Dolphin Places shortcut to Storage if supported without overwriting mutable bookmarks.
- Support ext4, Btrfs, exFAT and NTFS after validating distro support and filesystem-specific permissions. LUKS unlocking, multi-device filesystems and unusual filesystem layouts are out of scope unless separately approved.
- Research supports a configurable network backend; implement NFS first. Confirm whether SMB/CIFS or SSHFS is actually needed before adding those backends, especially SSHFS authentication/lifecycle. A genuinely user-space FUSE mount (if separately needed) may be managed by Home Manager, not forced into fstab; it is not a substitute for the agreed local cloud synchronization. Do not silently substitute protocols or introduce unnecessary dependencies.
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
    "NAS": {"kind": "network", "protocol": "nfs", "hosts": [], "sourceRef": "nas", "mountPolicy": "on-demand", "backupExclude": true},
    "Research": {"kind": "network", "hosts": [], "sourceRef": "research", "mountPolicy": "on-demand", "backupExclude": true},
    "OneDrive": {"kind": "sync", "client": "onedrive", "hosts": ["workstation-orcrb", "laptop-xps", "laptop-xps-2in1"], "backupExclude": true},
    "Nextcloud": {"kind": "sync", "client": "nextcloud", "hosts": [], "backupExclude": true},
    "Archive": {"kind": "host-specific", "hosts": [], "backupExclude": true},
    "Backup": {"kind": "host-specific", "hosts": [], "backupExclude": true},
    "ExternalSSD": {"kind": "portable", "hosts": "all-personal", "identityRef": "external-ssd", "mountPolicy": "on-demand", "backupExclude": true}
  }
}
```

Use a clear disabled/unconfigured state for missing real values, distinct from an enrolled drive that is simply disconnected. The example deliberately contains no actual device UUIDs, endpoints or invented assignments. Define per-host overrides for Archive/Backup and other locations only when necessary. If a location is explicitly enabled, incomplete or invalid source configuration must fail with an actionable diagnostic, not silently fall back. Internal and portable registrations may use a literal filesystem UUID or a Vault reference, exactly one, with a filesystem type, approved mount options and mountPolicy (`always` or `on-demand`). Internal entries require an explicit personal host (default current host at enrollment); portable entries without host restrictions apply to all personal hosts, with no duplicate per-host UUID registrations. Allow different host-specific backends for a single logical name, but exactly one effective backend per host. A shared UUID must not be assigned to multiple logical targets on the same host. Store filesystem check/dump policy and approved options as typed, validated fields where needed, not raw fstab lines. A migration/adoption authorization is a separate local operation, not a reusable global flag.

Validate schema, safe single-component names (reject slash, dot components, traversal, control characters, case collisions and reserved names), allowed host IDs, backend-specific options, duplicate paths and resolved UUIDs, conflicting sources, and unsupported filesystem types. No arbitrary shell fragments, unconstrained fstab lines or unit text from data. Validate fstab escaping, allowed mount options, policy conflicts and duplicate effective targets. Keep public references and resolved secrets separate; Nix reads only the public manifest. Provide a synthetic manifest/identity fixture for tests. Verify the manifest is included in flake source evaluation and works with the existing path-based apply.

## 4. Privileged provisioning

Create focused tasks, proposed `ansible/tasks/storage.yml`, with narrowly scoped helpers/templates only where necessary. Import from the desktop baseline in `ansible/site.yml` after Vault variables are loaded. Keep check-mode and idempotence behavior explicit.

1. Discover the account via passwd/getent and verify the home, UID/GID and local target. Resolve logical paths to absolute paths. Reject symlinks, unexpected file types, unsafe ancestry, overlapping mounts, pre-existing nonempty anchors and foreign mount/fstab/unit conflicts. Never recursively chown, chmod, move or delete user data. Do not follow symlinks during privileged provisioning. Account for the fact that the home directory itself is user-controlled; protect against ordinary accidental writes, not a hostile sudo-capable user. Audit races and document the trust boundary.
2. Provision the namespace root and unmounted anchors root-owned and non-user-writable (proposed root 0755, mount anchors 0555). Enabled local sync directories are real user-owned writable directories; disabled locations remain protected. Never chmod/chown through an active mount or automount, or mask existing contents. Check mount tables before touching metadata; require an explicit migration when the existing state is ambiguous. Ensure `--home-only` cannot create writable substitutes for absent privileged anchors.
3. Manage only the feature's entries in `/etc/fstab`, preserving unrelated lines, comments, options and ordering. Verify the pinned development shell's `ansible.posix.mount` availability, version, check-mode and state semantics; prefer it where safe, with a narrow transactional editor/validator for adoption or migration if required. Do not use `state: mounted` for an on-demand entry or invoke blanket `mount -a`. Stage and validate the candidate with distro `findmnt --verify` (account for expected missing optional devices), preserve a root-only backup before mutation, and reload systemd only on changes. Systemd's fstab generator creates the units; derive their names with `systemd-escape --path --suffix=mount` and the corresponding automount suffix for inspection/control only. Never install parallel persistent native units for these paths. Verify dependencies including a separately mounted home. For `always`, mount the expected filesystem during apply if available and at boot; for `on-demand`, arm only the automount trigger without accessing the target. Do not restart an unchanged live mount. Install only needed distro packages. Preserve unrelated fstab, udev, udisks, Plasma and network configuration.
4. For NFS use one direct NAS mount, plus a separate Research mount if confirmed NFS. Verify server/export, NFS version, permissions, network dependencies and mount attempt timeouts. Avoid the old soft/intr defaults; prefer normal hard NFS semantics for data integrity unless an explicitly reviewed workload requires otherwise. Boot must not require NAS availability. Distinguish bounded initial mount attempts from potentially blocking I/O on an already mounted hard NFS share after network loss. Do not promise bounded I/O or silently fall back to local storage.
5. For block devices use stable filesystem UUIDs (not /dev/sdX or mutable labels). Verify actual device dependency/timeout behavior on the target systemd version. Use `nofail` and verified bounded device/mount timeouts for nonessential storage; confirm absent devices do not block boot. On-demand devices reconnect and retry on access; an absent `always` device may require an explicit mount/start after reconnect, unless a separately verified mechanism provides automatic recovery. Do not promise hotplug mounting for boot-only entries. Preserve native filesystem ownership for ext4/Btrfs; apply verified UID/GID and restrictive masks only for filesystems that require mount-time ownership, e.g. exFAT/NTFS. Verify Btrfs subvolume selection where relevant; reject ambiguous/multi-device or unsupported configurations. Consider nosuid/nodev and noexec only as appropriate for the workload; do not silently make research software unusable.
6. Ensure enrolled drives do not race with KDE/udisks automount. Prefer a per-device mechanism, verify whether systemd registration already suffices, and add narrowly scoped rules only if proven necessary. Never disable ordinary removable-device handling globally. Test hotplug, reconnect, mount on access and safe eject. Do not force/lazy unmount or power off devices with active users.
7. For SMB only if required, use scoped root-only credential files and no-log/no-diff provisioning; never embed passwords in fstab, unit text, command arguments, or Nix. Verify whether persistent root-only credentials are necessary for unattended automount and document their lifetime/cleanup. SSHFS, if needed, requires an explicit design for system-vs-user ownership and credentials; do not assume the existing SSH key can safely be reused by root.
8. Track only feature-owned fstab entries and auxiliary artifacts using explicit ownership metadata; do not claim foreign entries merely because their target matches. Compare effective configuration before reloading systemd. Changes to live sources, disabling and unenrollment must stop with a clear migration/eject instruction when busy, and remove only the known managed entry/rule after safe unmount. Never remove an anchor containing data. Keep check mode read-only and avoid triggering automount during diagnostics. Use non-triggering mount-table inspection and validate fstab and generated units before activation.

### Mount policy examples (illustrative, not final options)

```fstab
# Internal ext4 data drive, boot-time mount
UUID=<archive-uuid> /home/jonas/Storage/Archive ext4 defaults,nofail,x-systemd.device-timeout=5s 0 2
# Portable ext4 data drive, on-demand mount
UUID=<portable-uuid> /home/jonas/Storage/ExternalSSD ext4 defaults,nofail,x-systemd.automount,x-systemd.device-timeout=5s 0 2
# NFS share, on-demand mount
server:/export /home/jonas/Storage/NAS nfs defaults,_netdev,nofail,x-systemd.automount 0 0
```

Verify filesystem-specific options, fsck pass numbers, timeout semantics (device timeout is not an NFS I/O timeout), and boot behavior on Kubuntu before adopting these examples. Use `x-systemd.mount-timeout` where appropriate and verified. Vault-backed identifiers are private in Git, not necessarily on the deployed host: UUIDs in fstab and mount metadata may be locally visible. Never place actual credentials in fstab.

### Existing fstab adoption and migration

- Discover both persistent and live configuration: parse fstab with distro tools, inspect `findmnt`/mountinfo, resolve UUID/LABEL/PARTUUID/device aliases and detect native unit or udisks conflicts. Reject ambiguous matches, system/root/boot/home/swap entries, overlapping mounts, duplicate UUIDs/targets, and bind/subvolume cases that cannot be safely understood. Distinguish an existing managed entry from an unmanaged one.
- If the existing entry already targets the desired Storage path, offer explicit adoption: review source, filesystem, options, dump/pass values and mount policy, validate actual mount identity, and mark the entry managed without unnecessary unmount/remount. Preserve appropriate options and report any policy differences; do not silently change an existing live mount.
- If an existing entry targets a different path, require a separately confirmed local migration. Preview the exact old/new entry, dependent applications/services, old path references and new anchor. Back up fstab and record current mount state; stop dependent consumers and automounts, verify the target is safe and empty, and unmount normally (abort if busy). Replace only the selected fstab entry, validate and reload systemd, then mount or arm the new target according to policy. Verify actual source and access; for on-demand explicitly test first access in the authorized migration. Do not use force/lazy unmount, copy or erase data, or leave both old and new persistent entries. Editing fstab alone does not move an active mount.
- Keep migration separate from routine convergence and enrollment; no silent relocation on a normal apply. Revalidate the approved old entry/device at execution to detect stale state. On failure restore the original fstab entry/backup and prior mount state when safe, report partial state and stop if recovery cannot be verified. Document an explicit local adoption/migration command or playbook workflow with read-only preview; no production credentials in logs/diffs. Preserve old nonempty directories and unrelated administrator configuration.

## 5. Internal and portable drive enrollment helper (required deliverable)

Implement an executable repository helper `scripts/storage-enroll` (Python standard library or a small shell wrapper with a testable core; prefer Python for structured JSON and validation). It is invoked locally from a trusted checkout. It edits configuration, not disks, and does not run the full apply implicitly. Integrate with the existing dev shell and Vault password handling; no new task runner.

Proposed interface:

```sh
./scripts/storage-enroll discover
./scripts/storage-enroll enroll Archive --internal --mount always --vault
./scripts/storage-enroll enroll ExternalSSD --portable
./scripts/storage-enroll enroll Fieldwork --portable --device /dev/sdX1 --vault
./scripts/storage-enroll enroll Photography --portable --device /dev/sdY1 --public-uuid
./scripts/storage-enroll enroll Backup --portable --mount always
./scripts/storage-enroll list
./scripts/storage-enroll unenroll Fieldwork
```

The example device paths are selection inputs only; never persist them. Exact CLI syntax may be refined; support help, preview/dry-run and explicit confirmation. Require an explicit internal/portable mode (or interactive choice), with `--mount always|on-demand` override. Internal defaults to the current verified personal host and boot-time mounting; allow an explicit matching `--host HOST` but do not enroll an attached internal device for another host by accident. Portable defaults to all three personal machines and on-demand mounting; optionally accept a validated host allowlist. Enrollment must work for multiple logical names and require no manual per-host duplication for portable drives.

- Discover via distro `lsblk --json`, `blkid` and mount-table information; present filesystem UUID, type, label, size, transport and current mount state. Discovery is read-only. Require an unambiguous existing filesystem partition, explicit selection and confirmation. Resolve the real device again immediately before writing registration; reject root/boot/home/system/swap backing devices (including parent/mapper chains), ambiguous or duplicate UUIDs, conflicting logical names, unsupported filesystem types and ambiguous foreign mounts. A recognized existing data-drive fstab entry is not an automatic rejection: present adoption/migration choices and record only the registration after explicit confirmation; defer privileged changes to the separately approved local migration workflow in section 4. Refuse unsafe or busy migration. Never format, partition, unlock, relabel, wipe or write to the selected filesystem.
- Show a redacted registration preview: name, target, filesystem, internal/portable kind, host scope, mount policy, identity storage mode and existing fstab conflict/adoption/migration status. For a public repository recommend Vault mode when privacy is desired, with an explicit plaintext UUID option. UUIDs are identifiers, not credentials; serial numbers are unnecessary and should not be committed. Do not echo private identifiers into logs/diffs or command arguments in Vault mode.
- Write the shared manifest atomically with a concurrency/stale-state check; refuse unrelated edits or overwrites. For Vault mode reuse `ansible/vault/secrets.vault` and its existing password handling, using a stable logical reference. Design a safe encrypted edit transaction (e.g. `ansible-vault edit` with a trusted editor workflow); do not create decrypted copies in the checkout, pass secrets via arguments, or persist plaintext temporary files. Use restrictive ephemeral files only if necessary, with cleanup on failure/interruption. Validate both manifest and Vault changes before publishing; avoid half-registration, preserve unrelated Vault keys, and document recovery if interrupted. Never commit or push automatically.
- Re-enrolling the identical device/name/options is a no-op. Replacement with a different UUID requires an explicit, reviewed replacement operation and a safe unmount; never implicitly reassign a name. Unenroll removes only registration/configuration after confirmation; it never deletes data. Keep an audit of which hosts still need apply and safe cleanup; a disconnected host does not magically receive changes.
- After enrollment, print review/commit and deployment instructions: inspect redacted diff, commit the manifest and optional encrypted ciphertext, distribute the change, then run `./scripts/apply HOST --check --diff` and `./scripts/apply HOST --skip-system-upgrade` on the relevant personal machine(s). For portable drives, verify the same physical drive appears at the same path on each configured host; do not require plugging it into every host to register it. For internal drives, verify only the assigned host gets a persistent mount entry. If existing fstab configuration needs adoption/migration, perform the separately authorized workflow before routine apply; do not silently change it.
- Test interactive selection, noninteractive preview, duplicate UUIDs, system disk rejection, invalid names/hosts/policies, internal current-host default, portable global default, explicit policy override, existing fstab adoption/migration preview, missing/ambiguous devices, stale device identity, unchanged re-enrollment, Vault failures, interrupted writes, and unenrollment without data loss using fixtures and mocked commands. Never run destructive tests on actual devices.

## 6. User-space integration and cloud migration

Add `home/storage.nix` (or a small `home/storage/` module) to the common desktop composition only; remove obsolete NAS symlink examples and leave HPC unchanged. Read public manifest data to expose paths, status helpers and backup policy; do not create mount anchors or use home.file symlinks for the actual storage directories.

- Inspect pinned Home Manager OneDrive module at revision `b477e688fdb29844e805cc87dd2417875fbdb853` and the pinned client documentation. Preserve the existing `programs.onedrive.enable` configuration, avoid duplicate package/service ownership, and use the supported option/configuration for the local sync directory if available. Confirm the existing sync root, account state, monitor service and client migration requirements on each host. Do not automatically start a new sync against an empty directory or move existing data.
- For Nextcloud discover existing client, account and sync root first. If absent and explicitly enabled, choose a compatible client under the existing distro/Nix ownership rules; verify pinned options and live desktop integration. Use the supported account/sync-root setup, preserve writable client state and authenticate manually. Do not use a Nix-built Qt plugin in distro Plasma, commit tokens, or automate account login. If no safe declarative path option exists, document the manual setup instead of rewriting mutable config.
- Migration runbook: inventory and back up existing local sync data/config, stop the relevant sync service/client, confirm no pending changes, use the client's documented move/relink/resync procedure with owner approval, compare files and remote state, then resume and verify. No automatic deletion, mass resync or migration in activation. Keep old data until verification and rollback are complete.
- Provide a read-only `storage status` command distinguishing unconfigured, absent, automount armed, mounted expected source, wrong source and inaccessible. Avoid triggering all network mounts from status, login, shell prompt or Home Manager activation.
- Provide `storage require NAME` (with optional explicit mount attempt) for future storage-dependent scripts. Verify the actual filesystem and exact target, expected UUID or normalized network source and filesystem type, not just directory existence or an autofs entry. For vaulted identities, use a minimal Ansible-provisioned non-secret runtime identity/verification interface; never expose credentials or decrypted Vault content to Nix. If UUID privacy requires root-only metadata, design a narrowly scoped verification mechanism rather than leaking it or granting broad sudo. Verify ordinary-user access and expected writeability without destructive probing; explain the remaining race if media disappears after the check.
- Provide safe eject instructions and preferably a `storage eject NAME` helper using distro/systemd operations with explicit authorization where required. For on-demand entries stop the automount trigger before unmounting to avoid immediate retrigger, refuse busy mounts, report failures and rearm safely for later use. For always entries stop only the intended mount after confirming no consumers; document explicit remount/reconnect behavior. Never rewrite fstab merely to eject a drive. Verify interaction with Plasma and reconnect; never force removal.
- If feasible, add a single Storage Dolphin Places entry via a supported, non-destructive mechanism; preserve user bookmarks and distro Dolphin ownership. Do not require a graphical session for shell tools.

## 7. Backup policy

Generate a documented, machine-readable exclusion list and, if useful, a plain-text path list for future backup consumers. Default: exclude NAS, Research, OneDrive, Nextcloud, Archive, Backup and all enrolled internal/portable drives from general home backups. Always exclude Backup from recursive source selection. Allow explicit per-location exceptions with a documented separate backup policy; cloud sync is not backup. Avoid walking automount points merely to generate exclusions.

No new backup scheduler, repository, Borg/Restic service or destructive sync job. Document that generic rsync aliases are unchanged and that `--delete` requires source and destination validation. Future backup tools must apply the exclusion list explicitly and use the storage guard for both source and destination, verify expected mount identity after any mount attempt, and fail closed on absence or mismatch. Exclusions alone do not prevent writes to an unmounted destination. A preflight guard cannot guarantee the drive stays connected; design future jobs to handle I/O errors and avoid destructive operations after a failed check.

## 8. Implementation sequence and expected files

| Phase | Expected changes |
| --- | --- |
| 0. Discovery | Read-only host inventory and upstream version verification; establish actual sources, clients and existing data/mounts |
| 1. Manifest | `storage/locations.json`, schema/validation, fixture and documented host defaults |
| 2. Ansible | `ansible/tasks/storage.yml`, scoped fstab management and adoption/migration workflow, `ansible/site.yml`, scoped inventory integration, remove obsolete disabled NAS examples |
| 3. Enrollment | `scripts/storage-enroll`, internal/portable modes and mount policies, helper tests, encrypted/public identity workflow |
| 4. User integration | `home/storage.nix`, `home/common.nix`, targeted OneDrive/Nextcloud integration, status/require/eject helpers, exclusion policy |
| 5. Documentation and validation | `docs/storage.md`, `docs/vault.md`, architecture/validation notes, README, static tests and CI fixtures |
| 6. Live acceptance | Separately authorized deployment on a test host, then remaining personal hosts |

Keep changes minimal and explicit; paths above are proposed, not pre-existing. No new dependency or lock update without justification. Do not edit the production Vault during implementation without the owner's separate authorization and trusted local access. Keep the feature branch free of real network endpoints or hardware identifiers unless explicitly approved for publication.

## 9. Verification gates

### Source and static/build verification

- Inspect the actual target systemd, util-linux, udisks2, NFS client and supported filesystem tools; verify upstream semantics for fstab generator behavior, automount/device/mount timeouts, escaped generated units, network dependencies, fsck policy, `ansible.posix.mount` semantics, and eject/rearm behavior. Inspect pinned Home Manager and cloud clients before selecting options.
- Add focused tests (e.g. `scripts/test-storage.py`, `scripts/test-storage-enroll.py`) to `scripts/check-static`; cover schema, host selection, safe paths, fixture identities, fstab escaping/options and generated unit names, boot/on-demand policy selection, preservation of unrelated entries, adoption/migration conflict detection and rollback, secret redaction, check mode, non-triggering status, wrong source and autofs-only guard rejection. Use synthetic values only.
- Exercise Ansible with the existing integration inventory and synthetic `ansible_vault_file`; make storage fixture inputs explicit so CI does not attempt production mounts. Test enabled/disabled cases without requiring a real NAS or portable drive. Add disposable loopback filesystem or isolated VM tests where feasible; do not assume generic CI can mount filesystems. Validate candidate fstab with findmnt and inspect/verify generated units with systemd-analyze in an appropriate environment. Test an existing unmanaged fstab fixture at the desired path and a different path, duplicate source/target, busy device, stale approval, failed migration and recovery; assert unrelated lines are unchanged.
- Run `git diff --check`, `nix fmt -- --ci`, `./scripts/check` (includes shell/static, YAML, Ansible lint/syntax and Nix flake checks), targeted storage tests, and host-scope assertions. Preserve `flake.lock`; confirm HPC has no storage module, units, packages or changes. Report all unrun checks.

### Live acceptance (after separate authorization)

| Scenario | Expected result |
| --- | --- |
| Fresh host, no NAS or portable drive | Boot/login succeeds; protected placeholders; no writes to root filesystem via unavailable paths |
| NAS and Research reachable | Access triggers correct direct network mount; permissions and actual source verified |
| Network unavailable before access | Bounded mount attempt as configured; no writable fallback; no boot dependency |
| Network loss after mount | Behavior documented for hard NFS; no false success or fallback; recovery verified |
| Enrolled drive absent/present/reconnected | Same logical path and expected UUID; access works after reconnect; no duplicate KDE mount |
| Same enrolled portable drive on all three hosts | One global registration; same name and UUID, correct per-filesystem access |
| Internal drive enrolled on one host | Only that host gets an fstab entry; boot-time mount by default; other hosts have protected placeholders |
| Missing optional always-mounted drive | Boot/login succeeds; no writable fallback; explicit recovery verified |
| Existing fstab entry at correct path | Explicit adoption without duplicate entry or unnecessary remount |
| Existing fstab entry at old path | Reviewed migration changes only selected entry; correct source mounted at new path; old data preserved |
| Busy drive or failed fstab migration | No forced unmount; prior fstab and mount state restored when safe, or explicit recovery required |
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

Rollback is split by ownership: stop sync clients and restore previous client configuration/data paths using the documented migration rollback; safely stop feature-owned automounts, unmount only after confirming no users, and remove only feature-managed fstab entries/rules/credentials after review. Restore original adopted/migrated entries from the reviewed backup without clobbering unrelated subsequent administrator edits; validate fstab, reload systemd, restore prior mount state when safe and verify the actual source. Generated systemd units follow fstab; do not manually delete unrelated units. Preserve all data and unrelated mounts. Restore previous Home Manager generation as needed; it does not revert Ansible/systemd changes. Revert manifest/registration changes and restore prior encrypted Vault ciphertext if applicable, then apply the reviewed prior configuration. Never delete nonempty anchors or force unmount. Verify ordinary USB handling, old paths and client state before declaring rollback complete.

Review final diff and test evidence, record unresolved limitations and obtain separate approval before implementation, live deployment or merge.

## Execution record (2026-12-23)

Approved implementation on `feat/unified-storage`. Starting HEAD
`aa0db5f17badc1cb08d1043a2f586a199f41c787`; original plan blob `f2bfeedc4695a9356fd766ad68759212c3cf49b0`.
Owner explicitly approved deferring physical host discovery and proceeding
with synthetic fixtures and disabled defaults; no live deployment, device
enrollment, cloud migration or production Vault changes authorized.

| Step | Status | Evidence |
| --- | --- | --- |
| 0. Discovery | BLOCKED | Physical host inventory deferred by approved exception. Pinned source inspection: Home Manager b477e688fdb29844e805cc87dd2417875fbdb853, Nixpkgs 0239e8531fa85b5e6c75eb4bac462c20a9aae230, Ansible 14.6.0, ansible.posix 2.2.2 (release metadata), OneDrive 2.5.12. Actual target versions and runtime behavior not verified. |
| 1. Manifest | IMPLEMENTED — UNVERIFIED | Versioned disabled manifest, pure validator, synthetic fixtures, focused tests and schema documentation. Local isolated Python 3.12.3 copy: seven unit tests passed, py_compile passed, synthetic findmnt parsing verified spaces and hash escaping. All five tested blobs matched the published Git tree. Commit d0213c0aca9418cd8f040567bfdf0423d2e185e1; CI runs 51382664254 and 51383111994 completed successfully (Native validation, including full Nix/static and disposable Kubuntu Ansible integration). Manifest now consumed by desktop Home Manager; fixture and HPC-exclusion flake checks added; new CI static/build step failed, manifest evaluation not yet verified. |
| 2. Ansible | IN PROGRESS | Pure fstab candidate planner and renderer implemented; five focused fixture tests passed in isolated Python 3.12.3, py_compile passed; local util-linux 2.39.3 parsed generated synthetic candidate and systemd 255 escaped unit names. Disabled-anchor provisioning wired after Vault load; explicitly assigned local sync roots can be created or converted from empty protected anchors, preserving existing safe user-owned data. Three additional fixture tests added, execution pending. Enabled mount backends explicitly refused until the remaining transaction and activation layer is complete. Seven focused anchor fixture tests passed in isolated Python 3.12.3; py_compile passed. CI adds read-only preflight, root ownership, non-writability and repeat-check assertions. Anchor commit b54e0dada2e643d692f55d5c374e001b0aa99c66; CI run 51396848982 completed successfully, including disposable Kubuntu integration. Atomic fstab publication/rollback primitive added; six disposable-file tests passed and py_compile passed in isolated Python 3.12.3. Local util-linux 2.39.3 findmnt --verify reported an error for an absent synthetic UUID even with nofail; NFS synthetic source verified without network access. Pure adoption/migration candidate preview and stale approval check added, preserving original adopted lines and refusing active relocation. Six synthetic tests passed in the dedicated CI step (run 51402736248); additional preservation regression test added for separately mounted home and unrelated owned entries, execution pending. Target-version-aware validation of expected missing devices, live identity checks, privileged migration executor and activation remain pending. Owner approved NFS, SMB3 and SSHFS; public schema, secure candidate rendering, credential serialization and migration preview extended with six synthetic tests, CI pending. Root-only new credential bundle publication primitive and read-only Ansible runtime preflight added, including anonymous-memory ssh-keygen checks and five fixture tests passed in focused CI (51407881146). Network activation orchestration added with generated-unit ownership/source/options checks, on-demand/always selection, repeat no-op and attempted-unit rollback checks; five mocked tests pending CI. Network fstab/activation transaction composition added with six disposable/mocked tests, CI pending. Credential/runtime metadata publication, complete privileged preflight and integration, rotation, and live activation remain pending. Initial privileged Ansible integration, inactive migration/cleanup and systemd lifecycle now connected; enabled-backend CI and actual target semantics pending. |
| 3. Enrollment | IMPLEMENTED — UNVERIFIED | Public and encrypted UUID enrollment, interactive selection, redacted preview, atomic manifest/ciphertext transaction and manifest-only unenrollment implemented. Focused tests and real synthetic ansible-vault CLI roundtrip PASS (51637774117). Btrfs topology refused; actual device enrollment and recovery not verified. |
| 4. User integration | IMPLEMENTED — UNVERIFIED | Manifest-driven OneDrive, backup exclusions, storage status/require, local administrator eject/remount/cleanup implemented; focused tests and targeted host evaluation PASS on prior commits. Nextcloud deferred. Formatting remains failed and delegated to owner; actual mounted identity/access and cloud migration not verified. |
| 5. Documentation and validation | IN PROGRESS | Storage/network/Vault setup, migration, enrollment, recovery and staged rollout runbooks updated. Focused tests and synthetic Vault CLI roundtrip PASS; enabled-backend CI, full formatting/build and live acceptance pending. |
| 6. Live acceptance | BLOCKED | Separate authorization and real Kubuntu hosts required. |

Local isolated checks (not a full checkout): `python3 scripts/test-storage.py -v`
and `python3 -m py_compile storage/manifest.py scripts/test-storage.py`.
No Nix runtime available in that environment; `nix fmt -- --ci`,
`./scripts/check`, flake evaluation and real-host checks NOT RUN locally.
All live acceptance scenarios remain NOT VERIFIED. No production identities
or credentials were used. No changes to flake.lock or HPC configuration.

Approved design amendment: use `storage/locations.json` as the only storage inventory; native `programs.onedrive.settings` generates the client config, with no separate repository config file. Existing package and web app preserved. Local migration approval is required before activation; no real host assignments changed.

### User integration verification record (2026-12-23)

- Commit 79527646754d3a3c5120bb00bea39ca235090e79: six OneDrive
  migration guard tests and Python compilation PASS in a disposable local
  Python 3.12.3 copy. Both tested blob SHAs matched the committed tree.
- Commit 05a39afc3ffe7bd2413fe2f6a6d0ccb53995baf4: seven status/require
  fixture tests and Python compilation PASS in the same isolated environment.
  Both tested blob SHAs matched the committed tree. No actual mount or
  cloud client was accessed.
- Native validation [51400047249](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51400047249)
  and [51400431988](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51400431988):
  `Lint and build every host` (bash scripts/check) FAILED. The exact
  failing command/output is unavailable: connector rejected job log and
  annotation endpoints. Do not infer the cause. Integration jobs were
  still running at inspection. Separate formatting and targeted Nix
  evaluation steps added for diagnosis; existing full check retained.
- Local Nix evaluation, nix fmt -- --ci, full scripts/check and real-host
  acceptance NOT RUN (Nix unavailable locally, live deployment not
  authorized). Required checks remain unresolved. Do not deploy.

To reproduce from the feature branch checkout:

```sh
nix fmt -- --ci
for check in storage-workstation-orcrb storage-laptop-xps storage-laptop-xps-2in1 storage-hpc-exclusion; do
  nix eval --no-update-lock-file --raw ".#checks.x86_64-linux.$check.drvPath"
  printf '\n'
done
./scripts/check
git diff --check
```

Diagnostic run [51400756566](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51400756566)
on a46375d8ebce362361c42308acdaf973f52e7074: targeted storage host scope
and OneDrive settings Nix evaluation PASS (all four derivation paths);
repository formatting step FAIL. Exact formatter diff unavailable through
the connector. Simplified Nix expressions and multiline argument layout
without changing validation or the manifest-driven design; formatter and
evaluation must be rerun. No local nixfmt executable available.

Owner explicitly delegated Nix formatting to their local checkout and authorized continuing functional implementation while formatting remains unresolved. No Nix expressions changed in the enrollment increment. Existing formatter and full checks retained. New enrollment tests were NOT RUN at publication; subsequent focused CI passed. Formatting remains delegated to owner.

### Continued implementation verification

- [51402592020](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51402592020), commit d89975d86a3d90f8d228f584f67edd886c197259: focused storage Python tests PASS, targeted Nix host evaluation PASS, formatting FAIL.
- [51402736248](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51402736248), commit ead878d763fedddfa3f6aadc684978cee932c90d: focused storage Python tests PASS, formatting FAIL.
- [51402850441](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51402850441), commit 9f3007b4596b167607e61695ca3ffdac0116072b: sync-root provisioning fixture tests pending at last inspection.
- No Nix files or lockfile changed during these increments. No local test execution claimed; CI runs the focused tests independently of formatting. Privileged migration execution, Vault publication, live mount activation and live acceptance remain incomplete.

### Approved network protocol amendment (2026-12-23)

Owner explicitly requested NFS, SMB and SSHFS, and deferred Nextcloud.
This supersedes the earlier NFS-first-only scope. Keep Nextcloud disabled
and reject enabling it until separately requested. NAS, Research, Archive,
Backup and additional safe network names can select NFS, SMB3 or SSHFS
per disjoint host scope. The existing seven canonical paths are retained.
Use systemd/fstab for privileged mounts; no runtime Bitwarden dependency.
NFS uses conventional server-side UID/GID authorization (Kerberos not
implemented). SMB3 uses encrypted transport and a root-only credentials
file. SSHFS uses a dedicated noninteractive SSH key, independently
verified host key, strict checking, no agent/password fallback, and
local permission checks; no personal SSH key reuse. Initially restrict
SSHFS to DNS/IPv4 port 22 and absolute remote paths, SMB to DNS/IPv4
and a single share. Real compatibility, credentials and endpoints
remain unverified. No production assignments, Vault, Nix expressions,
lockfile or HPC configuration changed. No live deployment authorized.

Network verification: focused storage Python tests PASS on protocol commit
25d0755306eeef2f5e3231a53a338c68b064ab5f (run 51407558341), runtime identity
commit 96777aac70ce3dee46ca757becb3e714d1503756 (run 51407740949) and
credential preflight commit 09929dc6b369e36da47db1563b4510132993187e
(run 51407881146). Targeted Nix evaluation passed on the protocol commit;
formatting remains delegated to owner. Local anonymous-memory ssh-keygen
probe with a generated test key returned exit 0 for private/public host
key checks; no production key or network connection used. Full CI and
real systemd mount behavior remain unverified.

### 2026-12-24 privileged convergence increment

Prior run 51408249964: focused storage tests, targeted Nix evaluations and disposable Kubuntu Ansible integration PASS; formatting FAIL (owner handles formatting). Added Ansible package selection and privileged convergence for fresh network and ext4/exFAT/NTFS registrations, protected anchors, private credential bundles, fstab transaction, selected unit activation and runtime metadata publication. Existing managed changes/removal and foreign entries fail closed pending reviewed cleanup/migration. Missing optional UUIDs are parsed in the full candidate and excluded only from the subsequent distro verify pass; actual absent-device behavior needs VM validation. Check mode does not write or activate. Four new pure tests added; NOT RUN locally; CI pending. No real storage enrollment or Vault change. Btrfs, encrypted enrollment, explicit migration/cleanup and safe eject still pending. No Nix formatting changes.

Encrypted drive enrollment increment: added interactive partition selection and encrypted-only Vault publication via the existing ansible-vault CLI, with roundtrip validation and ciphertext rollback on ordinary manifest failure. No decrypted file is written to disk. Three mocked tests added; CI pending. Vault-backed unenrollment/cleanup and interrupted-transaction recovery still require review. No actual Vault accessed.

Safe lifecycle increment: added explicit local storage-control eject/remount commands (no force/lazy/poweroff), three mocked tests, and manifest-only unenrollment for vaulted block registrations with unused encrypted identity retained until all affected hosts are cleaned up. Added disposable Kubuntu enabled fixture for NFS and absent ext4 UUID automount, check mode and repeat apply. NOT RUN locally; CI pending. Existing entry migration/cleanup and credential rotation still require separate reviewed execution; no real device or share accessed.

Added explicit inactive migration/adoption execution through Ansible check-mode preview and matching one-use digest, plus local inactive owned-entry cleanup. Active adoption and noncanonical alias adoption still require manual reconciliation; no automatic relocation or unmount. Three migration preflight tests and a real synthetic ansible-vault CLI roundtrip CI step added; NOT RUN at publication. Functional devshell dependency PyYAML added; formatting left to owner. Cleanup retains credential files and identity metadata for manual reviewed cleanup; no production changes.

Added independent disposable LTS runner test for NFS, SMB3, SSHFS and absent ext4 UUID automounts, restricted credential permissions, no credential values in fstab, read-only check mode and repeat apply. No target access or actual remote connection. Existing full Kubuntu integration retained. Systemd missing-unit inspection accepts only explicit not-found state. CI pending. Focused tests passed on 4ba7195, 46ea519 and 5e52e0c; targeted Nix checks passed on first two. Formatting remains delegated. Real network connection, present-device mount, KDE interaction, boot/reconnect and full migration/cleanup verification still required.

2026-12-24 readiness review: focused storage tests and actual synthetic encrypted Vault CLI roundtrip passed on ebeab0dd15a78aa8e1a81090b2ab7460bed7b777 (51637774117). Latest all-protocol disposable LTS job 51637875348 pending at inspection. Added distro fstab options parser comparison and stale Vault checks on unchanged enrollment. No actual share/device configured. Final outcome remains PARTIALLY IMPLEMENTED / not enrollment-ready pending enabled-backend tests, formatting, live discovery and remaining limitations. The only Nix change is the functional PyYAML development-shell dependency; no formatting-only edits or lockfile changes.

Safety review: recheck protected anchors by descriptor immediately before publication/activation and require an empty protected anchor before explicit remount of an absent location. No active mountpoint is traversed. CI pending.

Enabled-backend run 51637875348 FAILED in the combined fixture step; exact log output unavailable through connector. Split the disposable job into setup, read-only preflight, apply, verification, repeat convergence and unconditional cleanup steps to isolate failure without weakening any assertions. Required enabled-backend acceptance remains FAILED until corrected and rerun.
