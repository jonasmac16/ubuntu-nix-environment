# PLAN.md — Declarative KeePassXC / KeePassDX Password Workflow

## Goal

Implement a declarative, privacy-focused password-management workflow across the three supported Kubuntu workstations and one Android phone.

- Linux password management uses KeePassXC, installed and configured declaratively with Nix Home Manager.
- Android password management uses KeePassDX.
- Syncthing synchronizes one KeePass database bidirectionally between the three Kubuntu hosts and the Android phone.
- All synchronization peer connections use the existing private Tailscale network and Tailscale MagicDNS names. Public discovery and relay infrastructure must not be required.
- rclone backs up the database to Koofr every hour from each Linux host. Each host writes to its own host-specific snapshot directory so backups from different machines cannot overwrite one another.
- The Koofr backend and an rclone crypt remote provide a second encryption layer, including encrypted remote filenames and directory names.
- Koofr and rclone crypt credentials are retrieved from the explicitly authorized Ansible Vault exception and materialized only for the active user session under `$XDG_RUNTIME_DIR`. Secrets must never enter Git, Nix evaluation, the Nix store, Home Manager-generated files, command-line arguments, or logs.
- The database itself is not created, initialized, unlocked, or overwritten by deployment. Home Manager creates the standard parent directory and synchronization configuration; the owner creates the initial database manually.

The feature applies to:

| Device | Role |
| --- | --- |
| `workstation-orcrb` | Kubuntu KeePassXC + Syncthing + hourly Koofr backup |
| `laptop-xps` | Kubuntu KeePassXC + Syncthing + hourly Koofr backup |
| `laptop-xps-2in1` | Kubuntu KeePassXC + Syncthing + hourly Koofr backup |
| One Android phone | KeePassDX + Syncthing-Fork; no Linux backup service |

The separate `bmrc-hpc` Home Manager profile is explicitly excluded. Do not install or configure KeePassXC, Syncthing, or backup services on BMRC HPC.

### Approved decisions

- Feature branch: `feat/keepassxc-syncthing-koofr`, based on `kubuntu`.
- Android synchronization client: Syncthing-Fork.
- Android password manager: KeePassDX.
- Extend the existing encrypted Ansible Vault for the Koofr application password and rclone crypt password material.
- Enable rclone crypt in addition to KDBX database encryption.
- Schedule backups hourly.
- Use a new standard database path: `~/Documents/Passwords/passwords.kdbx`.
- Leave database creation and initial master-password selection to the owner.
- Use Tailscale MagicDNS for peer addressing.
- Manage all three Linux hosts declaratively; document Android installation, enrollment, pairing and recovery as manual steps.

### Security and operational invariants

1. The KeePass master password is never stored in Ansible Vault, rclone configuration, Nix, Syncthing configuration, scripts, or documentation.
2. Do not commit decrypted Vault data, Koofr credentials, crypt passwords/salt, device certificates, private keys, or database files.
3. Do not put secret values in Nix expressions or derivations. Do not use `builtins.readFile`, Nix string interpolation, activation-package generation, or a Home Manager option to materialize secrets.
4. Ansible Vault tasks that handle credentials must use `no_log: true` and `diff: false`; failure output and tests must not reveal secret values.
5. The rclone environment file must live under the active user's `$XDG_RUNTIME_DIR`, be owned by the user and mode `0600`. It must be removed or recreated safely when credentials are rotated. No persistent plaintext credential file is acceptable.
6. No unattended script may initialize, replace, merge, or delete the KeePass database or resolve Syncthing conflicts automatically.
7. Do not enable public Syncthing global discovery, public relay use, or public NAT traversal for this private-only topology.
8. Backups are append-only timestamped snapshots. Do not use destructive `rclone sync`, mirror deletion, or automatic remote retention/deletion in the initial implementation.
9. Do not claim that Syncthing provides a database-aware merge or that simultaneous editing is safe. Document a single-writer workflow and recovery from conflict copies.
10. CI must use synthetic test credentials and fake/local remotes; it must never need the production Vault password, production Koofr access, or real device identifiers.

## Files to Modify

The implementation should make the smallest coherent changes and retain existing module conventions. Confirm exact Home Manager option names and existing task integration points against the repository's pinned sources before editing.

### New Home Manager modules and scripts

1. `home/applications/keepassxc.nix`
   - Add KeePassXC through the native Home Manager module where supported, otherwise use the smallest package declaration required.
   - Configure only conservative application preferences that are stable and supported by the pinned module.
   - Do not configure, write or generate a database, master password, key file, browser integration secret or automatic database unlock.
   - Avoid duplicate installation through APT and Nix.

2. `home/network/syncthing.nix` (or the repository's existing preferred network-module location)
   - Configure the Syncthing user service through Home Manager.
   - Declare the managed folder at `~/Documents/Passwords` and the approved Linux and Android peers.
   - Configure send-and-receive synchronization on the Linux hosts.
   - Disable global discovery, relays and NAT traversal. Disable local discovery if it is not required for the approved Tailscale-only topology.
   - Configure explicit Tailscale MagicDNS peer addresses and a listener/network policy that does not expose the synchronization port on public interfaces.
   - Keep the Syncthing GUI bound to localhost. Do not weaken GUI authentication or expose it through Tailscale Serve/Funnel.
   - Use a shared configuration source for common peer definitions; keep per-host identity and any required interface binding scoped to the host.
   - Do not commit fabricated device IDs. Actual device IDs and MagicDNS names must be supplied and verified before live activation. Device IDs are identifiers, not authentication secrets; device private keys and certificates remain local Syncthing state and must never be copied between machines.
   - Ensure the module is imported only by the three supported desktop host configurations, not the BMRC HPC profile.

3. `home/backup/keepass.nix`
   - Declare the user-level backup service and hourly timer.
   - The service must consume the runtime credential environment file and fail closed when it is missing, malformed, or unreadable.
   - Use a dedicated script under `scripts/` or a module-local script for source validation, stable-file checks, snapshot naming, locking and rclone execution.
   - Run only when the database exists and is a regular, non-empty file. Never create an empty database or upload a partial/nonexistent source.
   - Require the source file to have stable size and modification time across a short observation interval before snapshotting. Stage a local snapshot, recheck source metadata before upload, and abort rather than upload if the source changes during staging.
   - Use a lock (under the user runtime directory) to prevent overlapping timer executions.
   - Name snapshots with UTC timestamps and a host-specific directory, for example `Snapshots/<host>/YYYY/MM/DD/<UTC timestamp>.kdbx`.
   - Use `rclone copyto` or an equally non-destructive single-object copy to the rclone crypt remote. Never use `sync`.
   - Verify successful remote completion using the strongest verification supported by the Koofr backend and crypt remote without downloading the full backup on every hourly run. Document the verification semantics.
   - Log only non-sensitive status, source size, timestamp and exit status. Never print environment contents, remote configuration, passwords, or database contents.
   - Use a systemd user timer with `OnCalendar=hourly` and `Persistent=true`. A missed run while a laptop is off should be attempted once when its user manager next becomes active, not replayed once per missed hour.
   - Do not enable user lingering just to keep backups running after logout. Document that the timer runs while the user manager is active and catches up after the next login.

4. `scripts/backup-keepass`
   - Implement a strict, fail-fast backup runner with shell quoting, explicit error handling, UTC timestamping, locking, stable-source checks and safe temporary-file cleanup.
   - Accept only the expected database path and configured host identity; do not accept arbitrary remote deletion/sync arguments.
   - Do not accept secrets as command-line parameters.
   - Keep the staged plaintext KDBX snapshot inside a mode-`0700` temporary directory under `$XDG_RUNTIME_DIR` (or another verified private runtime location), and remove it on success, failure and signal exit.
   - Ensure the temporary snapshot is not added to Syncthing's shared folder and cannot be uploaded to an unencrypted Koofr remote.
   - Use the rclone crypt remote for all writes. The Koofr remote must not be used directly as the snapshot destination.
   - Exit non-zero on missing credentials, missing source, unstable source, failed copy, failed verification or cleanup failure that could leave sensitive plaintext behind.

### Ansible and Vault integration

5. `ansible/tasks/vault-keepass.yml`
   - Add a narrowly scoped task for the approved Vault exception.
   - Retrieve the Koofr account/application password and rclone crypt password plus salt from explicitly named Vault variables.
   - Materialize the rclone environment file under the invoking user's `$XDG_RUNTIME_DIR`; use restrictive ownership and mode `0600`.
   - Use `no_log: true`, `diff: false`, and safe cleanup/replacement behavior.
   - Validate that required variables exist and are non-empty without printing their values.
   - Do not run in Ansible check mode. Make check-mode behavior explicit and safe.
   - Do not write secrets into `~/.config/rclone/rclone.conf`, `/etc`, the repository, a Home Manager generation, or a Nix store path.
   - Handle absent runtime directory or missing Vault values with a clear, non-secret failure explanation. Do not silently deploy an enabled timer that cannot authenticate.
   - Ensure secret rotation updates the runtime file atomically and that stale temporary files are not retained.

6. `ansible/site.yml`
   - Integrate the new task at the existing Vault-loading/provisioning point, preserving the current deployment sequencing and tags.
   - Preserve the existing `ansible_vault_file` override used by integration CI.
   - Keep the task local-host guarded and avoid touching other machines.
   - Do not alter the existing Tailscale, SSH, Wi-Fi, VPN, cache, or other Vault consumers.

7. `ansible/vault/secrets.vault`
   - Do not edit the production encrypted ciphertext as part of the feature branch planning or implementation unless the owner explicitly performs and supplies the encrypted Vault update locally.
   - Document the required variable names and a secure owner-run command for adding values with `ansible-vault edit`; never request or receive decrypted values in chat.
   - Production secret population is an owner-operated deployment prerequisite, not a CI operation.

8. `.github/workflows/update-flake.yml` and/or CI fixtures
   - Extend the existing synthetic Vault fixture with unmistakably fake Koofr/rclone values only if needed for Ansible syntax and task-path testing.
   - Do not add production tokens or a real Vault password to repository settings or workflow files.
   - Ensure CI can validate task wiring without a production runtime directory or Koofr network connection.

### Registration, tests and documentation

9. `home/applications/default.nix` and the relevant common/host imports
   - Register KeePassXC and the network/backup modules using existing explicit-import conventions.
   - Ensure all three desktop hosts receive the common feature and `bmrc-hpc` receives none.

10. `scripts/test-keepass.py`
    - Add static regression coverage for package ownership, Home Manager imports, Syncthing settings, peer declarations, backup unit/timer configuration, secret handling, rclone crypt routing, and non-destructive behavior.
    - Assert that no secret values or secret files are embedded in generated Nix configuration.
    - Use fake device IDs, fake MagicDNS names and fake credentials only in the isolated test environment; never put live device identity into CI fixtures.

11. `scripts/test-backup-keepass.py` (or focused tests integrated into the existing static suite)
    - Exercise the backup runner using stubbed rclone and filesystem fixtures.
    - Cover absent/empty source, unstable source, source change during staging, missing environment file, malformed credentials, overlapping execution, copy failure, verification failure, successful upload, timestamp uniqueness, host-specific path isolation, and cleanup after all outcomes.
    - Assert that no delete/sync command is invoked and that no plaintext staged snapshot remains after success or failure.

12. `scripts/check-static`
    - Register the new static and backup regression tests in the existing test sequence.

13. `docs/keepass.md`
    - Document architecture, supported devices, Linux installation, Android app installation, Tailscale onboarding, Syncthing pairing, folder setup, database creation, KeePassDX setup, hourly backups, restore procedures, credential rotation and troubleshooting.
    - State clearly that the initial database must be created manually at `~/Documents/Passwords/passwords.kdbx` on one device before folder synchronization is enabled on the remaining devices.
    - Document that the Android folder path differs by Android app/storage-provider behavior and must be selected through Syncthing-Fork/KeePassDX rather than assumed by Linux configuration.
    - Document single-writer operation: save and close/lock the database on one device, wait for Syncthing to report synchronization complete, then open it on another device.
    - Explain conflict-copy handling and KeePassXC's database merge/recovery workflow. Never tell users to delete conflict copies before recovery.
    - Explain that an hourly backup captures the last saved on-disk database, not unsaved in-memory edits.
    - Explain that each Linux host writes a separate snapshot series; sleeping/offline hosts attempt a missed run after the next user session starts.
    - Document restoration from Koofr: restore to a separate local filename first, verify the rclone crypt credentials, open/validate in KeePassXC or KeePassDX, and only then deliberately replace the synchronized database after all peers are paused.
    - Include a concise lost-credential / crypt-key recovery warning: Koofr snapshots cannot be decrypted without the rclone crypt password and salt. Recommend securely preserving a recovery copy outside the repository and outside Koofr's encrypted remote.
    - Do not include real device IDs, MagicDNS names, credentials, personal account details or database contents in documentation examples.

14. `docs/vault.md`
    - Explain the narrowly scoped Koofr/rclone credential exception and its runtime-only materialization.
    - Preserve existing Bitwarden guidance and all current Vault consumers.
    - Document how the owner adds the required values without exposing them in repository files or terminal history.

15. `docs/architecture.md` and `docs/validation.md`
    - Add a concise description of the ownership and data flow.
    - Distinguish CI/static validation from physical Linux/Android, Tailscale, Syncthing and Koofr acceptance.

16. `README.md`
    - Add the new password-management runbook to the documentation table.

## Step-by-Step Implementation

### Step 1 — Reconfirm upstream and pinned-module behavior

Before editing, inspect the exact sources selected by `flake.lock` and verify:

- The pinned Home Manager module options for KeePassXC, Syncthing and rclone.
- The pinned Syncthing module's service, folder, device, discovery, relay and listener option names and systemd user-unit behavior.
- Whether KeePassXC is an independent Nix application in this repository's ownership model and whether its selected package is available for the pinned `x86_64-linux` system.
- The exact rclone Koofr and crypt backend option names, credential handling, environment-variable override semantics, password/salt representation, filename encryption and checksum/verification behavior.
- The systemd user timer syntax supported by the pinned Home Manager release.
- Syncthing's device address semantics for explicit `tcp://<MagicDNS-name>:22000` peers, listener binding, QUIC, discovery and relays.
- Current Syncthing-Fork and KeePassDX release/install guidance, Android storage access and battery/background restrictions.
- Current KeePassXC database save behavior and KeePassDX compatibility with the chosen KDBX format/settings.

Do not assume option names or rclone environment variable behavior from memory. Record exact upstream references in documentation where useful. Do not update `flake.lock` merely to obtain a feature.

### Step 2 — Define peer topology and host inputs

- Define the supported peer set: `workstation-orcrb`, `laptop-xps`, `laptop-xps-2in1`, and the Android phone.
- Collect the actual Syncthing device IDs and Tailscale MagicDNS names for all four devices before live deployment. Device IDs must be obtained locally from each device's Syncthing identity; never copy one device's private certificate/key to another.
- Confirm the Tailscale MagicDNS names resolve from every participating device while connected to the tailnet.
- Decide and test the Syncthing listener binding/firewall policy so the TCP/QUIC transport is reachable over Tailscale but not exposed on public interfaces. Do not assume disabling relays alone makes a wildcard listener private.
- Configure Linux peers with explicit MagicDNS addresses and send-and-receive folder sharing. Configure the Android phone as a peer with manual folder acceptance and a user-selected writable local folder.
- Keep all peer IDs and addresses in one documented source of truth. If any value is host-specific, use explicit host configuration rather than duplicated magic strings.
- Do not deploy placeholder or example peer identities to a working host.
- Keep the device's Syncthing certificates and keys local and persistent. Do not reset device identity during normal configuration changes.

### Step 3 — Implement KeePassXC and shared database folder

- Add KeePassXC declaratively through the supported Home Manager module/package.
- Create `~/Documents/Passwords` with safe user ownership and permissions.
- Set the expected database path to `~/Documents/Passwords/passwords.kdbx` in documentation and backup configuration, but do not create the file.
- Configure Syncthing to synchronize the parent folder and the database file. Avoid unnecessary sharing of unrelated Documents content.
- Use conservative folder settings that preserve file data and avoid permission incompatibilities with Android.
- Do not configure an automatic startup command that opens or unlocks the database.
- Do not put the database or KeePassXC profile database/key material in Git, Nix store, Ansible Vault, or a public cloud folder.

### Step 4 — Implement Tailscale-only Syncthing

- Enable the Syncthing user service only in the three desktop host compositions.
- Configure the approved four-device peer set using actual IDs and MagicDNS addresses.
- Disable public global discovery, public relays and NAT traversal. Disable local discovery if direct MagicDNS/Tailscale addressing is sufficient and validated.
- Ensure Syncthing does not fall back to a public relay when a peer is unavailable.
- Bind or firewall Syncthing's listening socket so it accepts the approved Tailscale traffic only. Prefer a verified Tailscale-address-specific listener where stable and supported; otherwise implement and test an explicit interface firewall restriction without altering unrelated host firewall policy.
- Keep the GUI at loopback only; do not expose port 8384 on LAN or tailnet by default.
- Set suitable rescan/watch settings without causing unnecessary scans or battery consumption.
- Avoid aggressive file-versioning or conflict-deletion policies. Preserve the default conflict-copy behavior, or choose a documented non-destructive versioning policy only after upstream behavior is verified.
- Ensure the Syncthing service starts after networking is available and restarts safely after Tailscale reconnects. Do not make a failed Tailscale startup permanently disable the service.
- Keep Android's Syncthing-Fork background service, unrestricted battery use (where necessary), folder permissions and KeePassDX document selection as explicit manual steps.

### Step 5 — Implement Vault-backed rclone credentials

- Agree exact Vault variable names, for example:
  - `vault_koofr_user`
  - `vault_koofr_app_password`
  - `vault_keepass_crypt_password`
  - `vault_keepass_crypt_salt`
- The KeePass master password is not among these variables.
- Implement an Ansible task that runs only on the local supported desktop host, outside check mode, after the Vault has been loaded.
- Validate all required values without logging their contents.
- Write the environment file atomically under the invoking user's `$XDG_RUNTIME_DIR`, owner-only mode `0600`, with no task diff or log output.
- Confirm the chosen rclone configuration-by-environment approach works with the pinned rclone version for both Koofr and crypt remotes. If it does not, stop and design an equally safe runtime-only configuration; do not fall back to plaintext configuration in the home directory or Nix store.
- Do not make CI dependent on the production Vault. Use synthetic values and verify only safe task behavior.
- Document the owner's local Vault edit procedure. The encrypted Vault ciphertext itself is not modified by the feature branch.

### Step 6 — Implement non-destructive hourly backup

- Create the Home Manager systemd user service and timer for hourly execution.
- Add a dedicated script that validates the source, acquires a lock, checks source stability, creates a private staged snapshot, rechecks source metadata, and uploads through the crypt remote.
- Use a host-specific remote prefix to prevent collisions when more than one Linux device backs up during the same hour.
- Include UTC date/time in every snapshot name. Guarantee distinct names even if a run is retried in the same timestamp interval.
- Use a single-object copy operation. Never use `rclone sync`, `purge`, `delete`, `move`, or remote cleanup.
- Ensure the crypt remote encrypts filenames and directories as well as file contents. Verify exact crypt settings against rclone's pinned version.
- Fail closed if secrets are absent, source is empty/unstable, the service is already running, remote is unavailable, or verification fails.
- Clean plaintext staging data on every exit path. Use runtime storage only, restrictive permissions and traps; never leave staged plaintext in the synchronized database folder.
- Keep logs useful but non-sensitive. Never emit rclone config, passwords, env values or database content.
- Do not add automatic retention/deletion in this feature. A retention policy can be a later separately reviewed change after real restore testing.

### Step 7 — Android onboarding and recovery documentation

- Document installation of Tailscale, Syncthing-Fork and KeePassDX from their official distribution channels.
- Document tailnet enrollment and verification of MagicDNS resolution.
- Document obtaining the Android Syncthing device ID, adding/accepting the phone as a peer, and selecting a writable folder.
- Document creating the database manually on one Linux host before pairing the other Linux hosts and the Android phone to the folder. Avoid two independent initial databases.
- Document opening the synchronized KDBX file through KeePassDX's storage provider/document picker.
- Explain background/battery restrictions, offline operation, first sync, file versioning/conflict copies and how to verify synchronization status.
- Document that KeePassDX and KeePassXC share the database file but do not share application configuration or biometric unlock settings.
- Document the single-writer workflow and safe recovery from a conflicting copy.
- Document restoration of a dated Koofr snapshot to a new local file, decrypting it through the crypt remote, validating it in a password manager, and only then replacing the shared database.
- Document the consequences of losing the rclone crypt password or salt; Koofr cannot recover or decrypt the encrypted remote without them.

### Step 8 — Add automated regression tests

- Test Home Manager evaluation for all three desktop hosts and BMRC HPC exclusion.
- Test KeePassXC package declaration and expected folder path.
- Test that Syncthing service is enabled only on the three desktop hosts; peer IDs, folder path, send/receive mode, MagicDNS addresses, private discovery settings, listener restriction and loopback GUI are correct.
- Test that no example/placeholder device identity can reach a deployable configuration.
- Test the systemd user service and hourly persistent timer, environment-file dependency and safe failure when credentials are missing.
- Test rclone crypt remote construction and that all upload commands target the crypt remote, never the clear Koofr remote.
- Test host-specific snapshot path and unique UTC naming.
- Test that backup scripts never issue destructive rclone commands and clean staged plaintext on success, failure, signals and interrupted uploads.
- Test the Ansible task in check mode, with missing variables and with synthetic credentials; assert `no_log`, `diff: false`, restrictive mode and runtime-only destination.
- Ensure CI's throwaway Vault fixture and existing Tailscale/SSH/Wi-Fi fixtures remain independent.
- Register the new tests in `scripts/check-static`.

### Step 9 — Documentation, formatting and full repository validation

- Update README, architecture, Vault usage and validation documentation.
- Run the existing `scripts/check-static` plus the new tests.
- Run YAML lint and Ansible syntax/lint checks through the repository's supported development shell.
- Run `nix fmt -- --ci` (or the exact repository-supported formatter check).
- Evaluate/build all three desktop Home Manager activation packages and the BMRC HPC configuration. Assert BMRC excludes these modules.
- Run `scripts/apply HOST --check --diff` on an authorized Kubuntu host after review of the Vault task's check-mode behavior. Check mode must not materialize credentials or modify system/user state.
- Inspect generated Home Manager outputs and systemd unit files to ensure no credentials, database data, private device keys or decrypted secrets appear in the Nix store.
- Inspect the final diff and confirm `flake.lock` is unchanged and no unrelated files were modified.
- Do not claim CI validates real Syncthing, Tailscale, Android or Koofr connectivity.

### Step 10 — Manual live acceptance on real devices

Perform this only after the owner has reviewed the implementation and supplied actual peer IDs/MagicDNS names and production Vault values locally.

1. Back up existing KeePass data independently before first deployment.
2. Create and enroll Tailscale on the Android phone; verify MagicDNS and direct tailnet connectivity across all four devices.
3. Apply the configuration on each Linux host; verify KeePassXC and the Syncthing user service.
4. Create the initial KDBX database manually on exactly one Linux host at `~/Documents/Passwords/passwords.kdbx`. Choose and record the KDBX version and compatible settings; do not put the master password in the repository.
5. Verify the file appears on the other two Linux hosts and the Android phone. Confirm one-way changes from each device propagate to all other peers.
6. Verify Syncthing reports direct connections over the Tailscale network, not public relays or global discovery. Verify the local GUI is not accessible remotely.
7. Test offline/reconnect behavior and laptop suspend/resume. Confirm the service reconnects and converges after Tailscale becomes available.
8. Test simultaneous edits only in disposable test databases. Confirm conflicts are preserved as conflict copies and that the documentation's recovery procedure works. Do not test by risking the production password database.
9. Verify the hourly timer triggers, uses the Koofr remote through crypt, writes to the correct per-host encrypted path, and leaves no plaintext runtime staging file behind.
10. Inspect Koofr through the normal account UI and verify that remote names/directory names are encrypted and snapshots from different Linux hosts are isolated.
11. Restore a dated backup to a separate local filename, decrypt it through rclone crypt and open it successfully in KeePassXC/KeePassDX. Do not replace the live database until the restore is proven.
12. Rotate one synthetic/approved credential in a controlled test, confirm Ansible updates the runtime environment file safely, and verify the next backup succeeds.
13. Confirm no secrets are present in task output, journal logs, process arguments, Nix store paths, Home Manager generations, Git diffs or CI artifacts.
14. Record live results separately from static CI results. A passing build is not proof of synchronization, backup, restore, or Android runtime behavior.

## Verification

The feature is complete only when all applicable gates pass.

### Static and CI acceptance

- KeePassXC is declaratively installed on all three supported Kubuntu hosts and excluded from BMRC HPC.
- The parent database directory and expected path are consistent across Home Manager, Syncthing, backup script and docs.
- No database file or master password is created or materialized by deployment.
- Syncthing is configured for the four approved peers with actual device IDs and MagicDNS addresses; all public discovery/relay/NAT paths are disabled as intended.
- The Syncthing listener and GUI are not exposed on public/untrusted interfaces.
- Android is documented with Syncthing-Fork and KeePassDX, including manual Tailscale onboarding and folder acceptance.
- Ansible Vault variables are consumed only at runtime; task output and diffs are suppressed; runtime environment file is mode `0600` under `$XDG_RUNTIME_DIR`.
- No Koofr or crypt credential is embedded in Nix store outputs, repository files, scripts or generated Home Manager configuration.
- Hourly backup timer is persistent and host-specific; rclone writes through crypt using non-destructive single-file copies.
- No automatic remote cleanup is implemented.
- Backup script tests cover missing source/credentials, unstable source, upload/verification failure, concurrency, timestamp collisions and cleanup.
- Static tests, formatter, Ansible syntax/lint, and all host Home Manager evaluations/builds pass.
- Existing Vault consumers, deployment sequencing, Tailscale provisioning, Nix pins and unrelated configuration remain unchanged.

### Live acceptance

- All three Linux hosts and the Android phone are enrolled and resolve one another through Tailscale MagicDNS.
- Syncthing connects directly across the private tailnet, maintains bidirectional convergence and does not rely on public relays.
- KeePassXC and KeePassDX open and edit the same manually created KDBX database.
- A saved database change from each of the four devices reaches the other three.
- Conflict behavior is non-destructive and recovery has been tested with disposable data.
- Hourly backup runs on the Linux hosts, including catch-up after a device is offline, and snapshots are encrypted at the remote path.
- A Koofr snapshot restores and opens successfully as a separate database copy.
- No secrets or plaintext staged snapshots remain in logs, the Nix store, persistent plaintext config or the repository.

### Explicit limitations

- Hourly snapshots protect the most recently saved on-disk database, not unsaved KeePassXC edits.
- Syncthing is file synchronization, not a database-aware transaction coordinator. Simultaneous edits can create conflict copies; the workflow is single-writer.
- An offline/suspended laptop cannot create its scheduled backup until its user service manager next runs.
- The Android phone does not run the Linux Koofr backup service. Its database changes sync to Linux peers, which provide the cloud backup.
- Losing the rclone crypt password or salt makes the remote snapshots unrecoverable even if Koofr account access remains available. Keep an independent recovery copy.
- CI cannot certify live Android background execution, Tailscale routing, Syncthing convergence, Koofr credentials, or restore success.

## Upstream References

- Home Manager KeePassXC module: https://github.com/nix-community/home-manager/blob/master/modules/programs/keepassxc.nix
- Home Manager Syncthing module: https://github.com/nix-community/home-manager/tree/master/modules/services/syncthing
- Home Manager rclone module: https://github.com/nix-community/home-manager/blob/master/modules/programs/rclone.nix
- Syncthing documentation: https://docs.syncthing.net/
- Syncthing device discovery and relay configuration: https://docs.syncthing.net/users/config.html
- Syncthing conflict handling: https://docs.syncthing.net/users/syncing.html
- Syncthing-Fork Android client: https://github.com/researchxxl/syncthing-android
- KeePassDX: https://github.com/Kunzisoft/KeePassDX
- KeePassXC: https://keepassxc.org/docs/
- KeePassXC database format and compatibility: https://keepassxc.org/docs/KeePassXC_UserGuide
- rclone Koofr backend: https://rclone.org/koofr/
- rclone crypt backend: https://rclone.org/crypt/
- rclone configuration via environment variables: https://rclone.org/docs/#environment-variables
- Ansible Vault: https://docs.ansible.com/ansible/latest/vault_guide/index.html
- systemd user timers: https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html
- Tailscale MagicDNS: https://tailscale.com/kb/1081/magicdns/
- Koofr version history: https://koofr.eu/help/create-upload-and-rename-files/how-many-past-versions-of-the-files-are-stored-in-koofr/
