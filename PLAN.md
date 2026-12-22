# PLAN.md — Kubuntu 26.10 workstation configuration branch

## Goal

Establish this feature branch as a working version of the repository that can be installed **on top of a fresh, already-installed Kubuntu desktop**, with the target Kubuntu release controlled from one small settings file.

The deliverable is a coherent, tested repository branch whose bootstrap, preflight, Ansible provisioning, Home Manager activation and postflight checks work against the configured Kubuntu release on the repository's supported desktop host profiles.

Changing the target for a later Kubuntu release should be a simple settings-file edit: update the release version and release name (and the corresponding Ubuntu series codename in the same file). No script, Ansible playbook, test, workflow or documentation should contain a second independently maintained copy of the active release identity.

For the initial implementation, the settings file targets **Kubuntu 26.10 (Stonking Stingray)**. The installable OS is installed separately; this repository installs the workstation configuration on top of it.

## Scope and fixed decisions

- Initial target: **Kubuntu 26.10 (amd64)** on a fresh desktop installation.
- Introduce one authoritative root-level settings file, proposed path: `kubuntu-settings.yml`.
- The settings file contains the active Kubuntu version, human-readable release name and Ubuntu series codename. Initial values must be confirmed from official release metadata before implementation; do not infer or hard-code them elsewhere.
- To target the next Kubuntu release later, edit only the release identity values in `kubuntu-settings.yml`. All runtime checks, Ansible, tests, CI and generated documentation/status must consume the same settings.
- Keep the operating-system installation external to this repository. Do not implement or invoke `do-release-upgrade`, automate OS installation, repartition disks, reboot or upgrade a production host.
- Make the smallest coherent changes needed for this branch to bootstrap, validate and deploy on the configured Kubuntu release.
- Keep the existing workstation architecture: Kubuntu owns the OS and Plasma runtime; Ansible verifies distro prerequisites and provisions justified host extras; Nix/Home Manager owns user-space applications and configuration.
- Preserve the three desktop host profiles: `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1`.
- Keep `bmrc-hpc` independent. Do not add it to the Kubuntu Ansible inventory or change its cluster runtime.
- Keep the existing `kubuntu` (26.04 LTS baseline branch) workstation configuration unchanged. The owner-approved Step 8 amendment permits only the CI orchestration and dependency-maintenance changes needed for independent validation and weekly flake updates of both release tracks, including their authoritative CI release configuration. Do not add release discovery, scheduled OS-release candidate PRs or promotion machinery.
- Keep Nix dependency updates separate from OS compatibility. Preserve `flake.lock` unless a specific compatibility failure demonstrates that a pin must change. Explain and validate every required pin change.
- Do not change `home.stateVersion`.
- Never claim graphical or physical-hardware compatibility from Nix evaluation or headless CI alone.
- Do not automatically delete files, remove repositories, change drivers, replace PAM/SDDM configuration or alter user data.

## Settings-file contract

Create exactly one active release settings file at the repository root:

```yaml
kubuntu:
  version: "26.10"
  release_name: "Stonking Stingray"
  ubuntu_codename: "stonking"
  architecture: "amd64"
```

The example values above are the initial target and must be checked against authoritative Kubuntu/Ubuntu release metadata as part of implementation.

Requirements:

1. `version` is the canonical numeric OS version compared with `VERSION_ID`.
2. `release_name` is the human-readable Kubuntu release name, used in user-facing status and documentation.
3. `ubuntu_codename` is the Ubuntu series codename compared with `VERSION_CODENAME` / `UBUNTU_CODENAME` and used for suite-specific repository configuration.
4. `architecture` declares the supported installation architecture.
5. The settings file is the only manually maintained source of the active release identity. Do not repeat version strings, marketing names or codenames in scripts, Ansible, test fixtures or workflows.
6. A small dependency-light parser/loader should validate required keys, accepted types, non-empty values and safe version/codename formats. Fail closed on missing, duplicate, malformed or unsupported settings.
7. Provide a single stable interface usable by shell scripts, Python tests/tools, Ansible and GitHub Actions. Prefer one parser that emits validated key/value output or JSON; do not independently parse YAML in Bash and Ansible.
8. Pass the parsed values into Ansible as explicit extra variables or generated inventory variables. The playbook must assert both numeric version and codename against gathered OS facts.
9. Tests should use temporary settings-file fixtures or explicit parser input overrides, not environment-specific copies of the active version literal.
10. The normal user workflow for a later release should be: edit the release identity values in `kubuntu-settings.yml`, validate official package/repository/runtime compatibility for that target, run the candidate checks, then commit the settings and corresponding compatibility changes together.

Changing the settings file selects the intended target; it does not by itself prove a new release is compatible. This branch must fail safely on the wrong host OS until the relevant target compatibility work has been completed.

## Repository baseline and current coupling

The feature branch was created from `kubuntu` at commit `dd3bbdee9d222e03db34635583ac4e8a36fbd12f`. The current repository targets Kubuntu 26.04 / Ubuntu `resolute`.

The following areas currently enforce or encode the 26.04 baseline and must be reviewed so they consume the central settings instead:

- `scripts/bootstrap`
- `scripts/apply`
- `scripts/update`
- `scripts/upgrade-system`
- `scripts/check-kubuntu`
- `ansible/site.yml` and imported Ansible tasks
- `scripts/test-deployment.py` and `scripts/test-system-upgrade.py`
- `.github/workflows/check.yml`
- `.github/workflows/update-flake.yml`
- `.github/kubuntu-integration-inventory.yml`
- `README.md`
- `docs/kubuntu-migration.md`
- `docs/architecture.md`
- `docs/validation.md`
- `docs/flake-updates.md`
- `docs/application-modules.md`

The Ansible playbook and documentation also contain suite-specific external APT sources, including Tailscale, KDE Rounded Corners and Dell OEM provisioning. The required Kubuntu packages, expected file paths, services, SDDM/PAM checks and Plasma runtime assumptions were validated against the 26.04 archive and need revalidation against the configured target release.

The current Plasma evidence targets Plasma 6.6 / Qt 6.10 and includes one deliberately Nix-managed native extension (Panel Colorizer). Its successful build does not prove that the distro Plasma process can load it. Live testing is required on the target Kubuntu desktop.

## Implementation plan

### 1. Confirm the initial Kubuntu 26.10 target

- Verify the official Kubuntu 26.10 release identity, human-readable release name, Ubuntu codename, architecture, release notes and archive availability.
- Populate `kubuntu-settings.yml` with the verified initial values.
- Install a clean Kubuntu 26.10 amd64 desktop in a disposable VM for initial integration work.
- Record actual versions of Plasma, Qt, KDE Frameworks, KWin, SDDM, kernel and key desktop packages in the validation record.
- Check whether a standard `kubuntu-desktop` installation provides all packages and distro-owned files the repository requires.
- Check the supported release-upgrade route only as contextual documentation; do not implement or execute it.

Do not guess or carry forward Ubuntu codename, package versions or archive suite from the 26.04 configuration.

### 2. Implement the central settings loader

- Add the settings file contract described above.
- Add a small shared loader/validator and a stable machine-readable output mode.
- Ensure all consumers resolve the settings file relative to the repository root, not the current working directory.
- Allow tests to supply a temporary settings file without changing the checked-in settings.
- Fail before privileged operations or deployment when settings cannot be loaded or validated.
- Add a test proving that changing the fixture's version, release name and codename changes all consumer outputs without editing those consumers.
- Search the repository for active release literals and ensure the only authoritative values are in `kubuntu-settings.yml`. Historical validation records may mention past releases when clearly labelled as historical evidence.

### 3. Make bootstrap and deployment consume the settings

Review and refactor:

- `scripts/bootstrap`
- `scripts/apply`
- `scripts/update`
- `scripts/upgrade-system`
- `scripts/check-kubuntu`

They must load the same validated settings and compare the local `/etc/os-release` identity against configured version and codename, as well as architecture and local-host identity.

Keep fail-closed behaviour: if the host does not match the configured Kubuntu/Ubuntu target, deployment must stop before Ansible or Home Manager activation.

Normal package update behaviour remains conservative. `scripts/upgrade-system` continues to perform only the existing package-upgrade transaction; it must never become a distribution release upgrader.

Error messages and status output should name the configured Kubuntu release using `release_name` and `version`, rather than embedding a literal release string.

### 4. Adapt and verify Ansible provisioning

Review the full playbook and imported tasks against the configured release archive and supported host hardware.

- Revalidate required Kubuntu desktop packages and package names.
- Revalidate distro-owned file paths, systemd services, SDDM selection, PAM, Plasma Wayland session and Qt D-Bus helpers.
- Make suite-specific external APT source configuration derive its suite from `ubuntu_codename` where the vendor supports that suite.
- Update a vendor suite only after confirming the vendor actually publishes and supports it. Do not silently use the previous suite on a new OS.
- Verify repository signing-key and source configuration remain scoped and secure.
- Check package availability and compatibility for GPU tooling, TLP, Apptainer, camera/OEM packages, convertible sensors and other host-specific tasks.
- Preserve hardware detection and fail-closed guards. Do not mock missing hardware to make CI pass.
- Preserve explicit checks for retired Nix-Plasma artifacts. Do not automatically remove administrator-owned or package-owned files.
- Ensure all three host profiles converge using disposable CI variables, never the production Ansible Vault.

The configured codename should flow into Ansible from the central loader; do not maintain a second suite variable that must be manually changed during each release iteration.

### 5. Validate Plasma, Qt and Home Manager integration

Keep the runtime ownership boundary defined in `AGENTS.md`: Kubuntu supplies Plasma, KWin, Qt, KDE Frameworks, SDDM, PAM, portals and KDE-integrated applications. Home Manager supplies user-space configuration and applications.

Against the configured target runtime:

- Verify Home Manager and plasma-manager evaluation/builds for all three desktop hosts.
- Verify distro-owned KDE applications resolve to distro binaries and are not duplicated by Nix.
- Check generated startup scripts, Qt/QML environment isolation, portal handling and session variables.
- Validate Plasma panels, desktop layout, wallpapers, theme, shortcuts, virtual desktops and KWin configuration.
- Test data-only extensions (including Nokara, Kröhnkite, Window Title Fork and PlasMusic Toolbar) in a real Plasma Wayland session.
- Build and attempt to load Panel Colorizer against the target runtime. Record exact result and errors. If it cannot safely load, resolve incompatibility or treat it as a blocker; do not weaken the runtime boundary by injecting a second KDE runtime.
- Verify SDDM login, logout, lock/unlock, screen sharing/portals where applicable, and session restart behaviour.
- Preserve existing Catppuccin and desktop configuration unless a demonstrated compatibility change is needed.

Nix evaluation and CI may establish build compatibility, but live desktop behaviour must be tested separately.

### 6. Update tests and disposable integration CI

Make automated validation exercise the release selected in `kubuntu-settings.yml`.

- Update OS-version and codename fixtures in `scripts/test-deployment.py` and `scripts/test-system-upgrade.py` to read the settings or generate fixtures from it.
- Add positive tests for the configured release and negative tests for unsupported versions/codenames.
- Prove that changing a temporary settings file updates the expected version, release name and codename consistently across shell, Python, Ansible inputs and workflow setup.
- Ensure a rejected host cannot progress into package mutation, Ansible or Home Manager activation.
- Update `.github/workflows/check.yml` and the Kubuntu integration flow to build an actual environment matching the configured release.
- Prefer a native runner image only after confirming its OS identity and Kubuntu package baseline. Otherwise use a reproducible disposable VM built from the official release image/archive and install the Kubuntu desktop stack.
- Do not label a generic Ubuntu image as Kubuntu without installing and verifying Kubuntu desktop packages.
- Run Ansible against all three desktop host profiles with the disposable integration inventory and dummy variables.
- Keep secret handling unchanged: CI must not read or decrypt production Vault data.
- Run `scripts/check`, shell/Python tests, Nix formatting, all-host Home Manager builds, `nix flake check` and applicable Ansible syntax/lint checks.
- Publish exact OS/package versions and test results. Mark graphical and physical hardware checks as skipped/unverified in CI rather than passed.

CI must derive the target image/release from the settings. It must not have a second manually maintained runner version that can drift from the settings file. If the requested image is unavailable, fail clearly and document the alternative reproducible VM route; do not silently test another release.

### 7. Document the install and the one-file release iteration

Update `README.md` and relevant migration/architecture/validation documentation so the branch has a clear, reproducible install procedure.

The procedure assumes the administrator has already installed the Kubuntu release specified in `kubuntu-settings.yml` and verified a working Plasma Wayland login, administrator access, fallback TTY/second-admin login and recovery backup.

Document the exact branch checkout and repository deployment sequence, adapting only after validating the existing scripts and commands:

```sh
git clone --branch feat/kubuntu-release-tracking https://github.com/jonasmac16/ubuntu-nix-environment.git
cd ubuntu-nix-environment
./scripts/bootstrap
. /etc/profile.d/nix.sh
./scripts/check
./scripts/apply "$(hostname -s)" --check --diff
./scripts/apply "$(hostname -s)"
```

Document the release iteration workflow:

1. Edit `kubuntu.version`, `kubuntu.release_name` and `kubuntu.ubuntu_codename` in `kubuntu-settings.yml`.
2. Confirm that the release is available and the exact identity values are correct using official Kubuntu/Ubuntu release information.
3. Update only the release-specific package, vendor repository and desktop compatibility details that genuinely differ.
4. Run the full validation matrix against a clean installation of that configured release.
5. Update the validation record and commit the settings change together with any required compatibility changes.

The settings file is the only release identity switch; it is not a promise that an arbitrary future release is already compatible. The branch must fail closed until the target is actually validated.

Include actual supported hostnames, prerequisites, Vault requirements, prompts, reboot conditions, login/session requirements, postflight command and known limitations. State clearly that the procedure installs repository configuration on an existing OS and does not upgrade the OS.

Update:
- `README.md` — installation instructions based on the configured release and pointer to the one-file release iteration procedure.
- `docs/kubuntu-migration.md` — distinguish a clean install of the configured release from historical 26.04 and retired-architecture procedures.
- `docs/architecture.md` — document the central settings contract, loader and runtime ownership.
- `docs/validation.md` — record exact test evidence, host coverage and outstanding live acceptance.
- `docs/application-modules.md` — update only release-specific package/repository references that were verified.
- `docs/flake-updates.md` — keep routine Nix dependency updates separate from OS compatibility.
- `AGENTS.md` — explain the settings-file source of truth, release iteration procedure and runtime ownership constraints.

Avoid editing unrelated application settings, shell aliases, desktop preferences or HPC configuration.

### 8. Validate and maintain both Kubuntu release branches

Once the feature implementation is established, extend the CI validation and weekly Nix flake dependency update workflows to cover both supported Kubuntu releases.

| Release track  | Branch                          | Initial target    |
| -------------- | ------------------------------- | ----------------- |
| Current LTS    | `kubuntu`                       | Kubuntu 26.04 LTS |
| Latest release | `feat/kubuntu-release-tracking` | Kubuntu 26.10     |

Requirements:

- Run the full CI validation suite independently against both release branches.
- Run weekly flake dependency update CI for both release tracks.
- Derive the target OS identity from each branch's authoritative release configuration.
- Validate dependency updates against the corresponding Kubuntu release before creating a dependency update pull request.
- Maintain independent `flake.lock` files and dependency update pull requests for each branch.
- Ensure failure on one release track does not prevent validation or dependency maintenance on the other.
- Account for GitHub Actions scheduled workflows running exclusively from the default branch.
- Never automatically merge dependency update pull requests.
- Preserve the existing runtime ownership, hardware verification and secret-handling boundaries.
- Record CI results separately for each release.

#### Additional acceptance criteria

- [ ] Full CI validation passes independently for both release tracks.
- [ ] Weekly flake update CI covers both release tracks.
- [ ] Dependency update pull requests target their respective branches.
- [ ] Failed validation prevents publication of a verified dependency update for the affected release.
- [ ] Both release tracks retain independent compatibility evidence.

## Validation and acceptance criteria

- [ ] `kubuntu-settings.yml` is the only manually maintained source of the active Kubuntu version, release name and Ubuntu codename.
- [ ] A shared loader validates the settings and exposes the same values to shell scripts, Python, Ansible and GitHub Actions.
- [ ] Changing only the release identity values in a temporary settings fixture changes all derived consumer values without modifying consumer code.
- [ ] Missing, malformed, conflicting or unsupported settings fail closed before any privileged or mutating action.
- [ ] A clean installation matching the initial Kubuntu 26.10 settings is available and its actual OS identity/codename is recorded.
- [ ] The feature branch can be cloned on that clean installation.
- [ ] `scripts/bootstrap` succeeds on the configured target OS and verifies the Nix daemon/profile correctly.
- [ ] `scripts/check` passes with the branch's locked dependencies.
- [ ] `scripts/apply HOST --check --diff` completes its intended non-mutating Ansible check.
- [ ] Full apply succeeds for each of `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1` in the disposable integration environment, with no production secrets.
- [ ] `scripts/check-kubuntu --preflight` and applicable post-activation checks pass on the target OS.
- [ ] Required Kubuntu packages, external APT repositories, signing keys, service states, SDDM/PAM, Wayland session and file paths are verified against the configured target.
- [ ] CI derives the target environment from the same settings file and does not maintain a duplicate version constant.
- [ ] Home Manager builds for all three desktop profiles and the separate BMRC HPC profile; `nix flake check` and formatting checks pass.
- [ ] No unintended KDE/Qt/Plasma runtime is introduced into the Nix profile or distro Plasma session.
- [ ] Data-only extensions are tested in the live target Plasma session.
- [ ] Panel Colorizer's native plugin is tested for actual loading in the live target session; result or blocker is documented.
- [ ] Host-specific GPU, IPU7 camera, TLP/power and convertible sensor checks are performed on applicable physical hardware or explicitly left unverified.
- [ ] Installation documentation accurately describes installing the repository on an existing configured Kubuntu system and does not claim to upgrade the OS.
- [ ] The `kubuntu` workstation configuration remains unchanged except for the explicitly approved Step 8 CI orchestration and dependency-maintenance scope.

## Explicit non-goals

- Discovering or automatically tracking every future Kubuntu release.
- Scheduled release monitoring or candidate-PR automation.
- A generic supported-release promotion system.
- Automatically upgrading Kubuntu 26.04 or any other OS release.
- Automatically upgrading, rebooting or modifying production workstations.
- Claiming live Plasma or hardware compatibility based only on CI or Nix builds.
- Combining OS compatibility work with broad Nix dependency updates or unrelated desktop changes.
- Changing the BMRC HPC runtime or its deployment workflow.

## Target summary

- **Branch:** `feat/kubuntu-release-tracking`
- **Settings file:** `kubuntu-settings.yml` (single source of active Kubuntu release identity).
- **Initial install target:** Kubuntu 26.10 amd64, with exact release identity verified during implementation.
- **Future release iteration:** update version, release name and codename in the settings file; all consumers derive their active target from it.
- **Repository role:** bootstrap, validate and provision workstation configuration on an already-installed matching Kubuntu OS.
- **OS release upgrade:** external and administrator-controlled; not part of this branch.
- **Current status:** implementation authorised; Source implementation committed; target VM, vendor/OEM and live desktop compatibility remain unverified. The configured release is not claimed compatible until acceptance criteria are evidenced.

## Implementation execution record

### Approval and baseline

- Owner approved implementation and the dual-release CI amendment on 2026-12-22.
- Inspected feature HEAD: `a0e9f144ad50a48f7cc03e8c270159a67984e0ed`.
- Original plan blob: `dea2302f6f779f3d26e58d0ce0a1bc7f0b9a9d9b`.
- Inspected LTS HEAD: `c07a4f1b61f646b30e666d674e639f179d0e140d`.
- The LTS branch is not changed by this initial commit. No lock update, production deployment, PR creation or merge is authorised by this record.

### Implementation checklist

| Step | Status | Evidence / remaining work |
| --- | --- | --- |
| 1. Confirm initial target | IMPLEMENTED — UNVERIFIED | Official release identity confirmed; settings file added. Clean installed VM, actual package versions and prerequisite checks not run. |
| 2. Central settings loader | IMPLEMENTED — UNVERIFIED | Strict Python loader, JSON and shell interfaces, fixture tests added; tests not run. |
| 3. Bootstrap and deployment | IMPLEMENTED — UNVERIFIED | Shared release/architecture/hostname guard and Ansible extra-vars; tests not run. |
| 4. Ansible provisioning | BLOCKED | Dynamic suite and publication guards added; actual vendor metadata, package compatibility and OEM mapping unverified. Historical camera mapping fails closed on other releases. |
| 5. Plasma and Home Manager | BLOCKED | Existing runtime ownership and pins preserved; live session and native plugin checks require target VM/hardware. |
| 6. Tests and integration CI | IMPLEMENTED — UNVERIFIED | Fixture tests, signed release-image guest matrix and candidate-lock integration workflow added; no CI run verified. |
| 7. Documentation | IMPLEMENTED — UNVERIFIED | Install, release iteration, ownership and historical evidence labels updated; live install not verified. |
| 8. Dual-release CI maintenance | IMPLEMENTED — UNVERIFIED | Independent latest/LTS validation, default-branch weekly orchestration and separate candidate-lock PRs configured. Initial CI runs observed; weekly execution not run. |

### Step 1 verification record (2026-12-22)

- PASS — Official Kubuntu release notes and announcement identify the initial target as Kubuntu 26.10 Stonking Stingray, released 2026-10-15; the announcement identifies the amd64 desktop ISO. The official image index uses the `stonking` series path. Sources: https://kubuntu.org/news/kubuntu-26-10-release-notes/ ; https://kubuntu.org/news/kubuntu-26-10-stonking-stingray-released/ ; https://cdimage.ubuntu.com/kubuntu/releases/stonking/release/ .
- Published ISO baseline (not observed installed versions): Plasma 6.7.5, Qt 6.11.2, KDE Frameworks 6.29.0, kernel 7.3.0-9.9. The release announcement documents an administrator-controlled upgrade route from the LTS; no upgrade is performed here.
- NOT RUN — Direct archive Release metadata retrieval was unavailable; vendor repository and package compatibility have not been verified.
- NOT RUN — Install the official amd64 desktop image in a disposable VM, verify a working Plasma Wayland login, and record the output of the following read-only commands inside that VM. The GitHub connector cannot provision or execute a target VM.

```sh
cat /etc/os-release
dpkg --print-architecture
uname -r
dpkg-query -W kubuntu-desktop plasma-workspace plasma-session-wayland kwin-wayland sddm plasma-desktop plasma-integration polkit-kde-agent-1 xdg-desktop-portal xdg-desktop-portal-kde konsole kate dolphin kde-spectacle systemsettings qdbus-qt6
dpkg-query -W 'libqt6core6*' 'libkf6coreaddons6*'
test -x /usr/bin/startplasma-wayland
test -x /usr/bin/qdbus6
test -f /usr/share/wayland-sessions/plasma.desktop
systemctl status display-manager.service
```

- NOT RUN — Repository deployment, shell/Python tests, Nix checks, Ansible convergence, graphical acceptance, physical hardware tests, and dual-release CI. All acceptance checkboxes remain unchecked. The current deployment scripts still enforce the previous LTS baseline; do not deploy this intermediate branch on the new target.
- BLOCKED — Continue to Step 2 only after the required Step 1 target-VM evidence is supplied or the owner explicitly approves deferring that verification to a later integration gate. No production host may be used for this check.

### Owner-approved deferral and source implementation (2026-12-22)

- Owner explicitly approved deferring live VM verification to integration/final verification and continuing source implementation. No acceptance criterion is waived.
- Added strict dependency-free settings parser, shared shell guard, explicit Ansible JSON input, fixture-driven regression tests and suite publication checks. No shell/Python/Ansible tests were executed in the connector environment. Run `python3 scripts/test-kubuntu-settings.py`, `python3 scripts/test-deployment.py`, `python3 scripts/test-system-upgrade.py` and `./scripts/check` from the repository root.
- Direct retrieval of the Ubuntu, Rounded Corners, Tailscale and Dell suite metadata was unavailable; publication checks in Ansible fail before repository configuration if the configured suite cannot be confirmed. This is not a claim of vendor support or signed package availability. The historical IPU7 OEM package mapping remains blocked for unvalidated releases; do not infer package names or bypass the hardware guards. Actual package/ABI and source compatibility remain required.
- No production deployment, lock change, or live graphical/hardware verification was performed.

### Integration CI and documentation implementation

- Source implementation adds a signed official Ubuntu release cloud-image QEMU guest per desktop host; the guest validates identity, installs Kubuntu desktop, runs bootstrap, Ansible check/apply/repeat with dummy variables and Home Manager activation/postflight. No production Vault is transferred. Generic runner OS is not claimed as Kubuntu. KVM is optional; software emulation may exceed runner time/disk limits. Actual image, package availability, bootstrap and convergence remain unverified. GitHub-hosted nested virtualization is not guaranteed.
- Weekly latest-release CI builds an updated lock, tests the exact source SHA and lock across the guest matrix, and only then creates a branch-specific dependency PR; it refuses publication if the target has advanced. No PR or lock update was created by this implementation commit.
- NOT RUN: `bash scripts/check`, `bash scripts/ci-kubuntu-vm HOST` on a disposable Actions runner, weekly workflow, live desktop tests. No acceptance checkbox is marked passed.

- Source review detected duplicated playbook sections introduced during automated text replacement; rebuilt the playbook from the inspected original with literal substitutions. Confirmed exactly two top-level plays and two pre-task sections by source inspection. YAML parsing, Ansible lint and execution remain NOT RUN.

### Dual-release CI execution record

- LTS CI-only commit: `0becf332060e8e5379b006ef12719ebbaa7a8c61` on `kubuntu`. Changed only CI workflows and their settings/loader; LTS deployment scripts, Ansible, Home Manager and lock remain unchanged. The LTS settings file is the CI release identity; the existing LTS runtime retains its historical fixed release guards under the owner-approved no-runtime-change boundary.
- Feature source commit before this record: `84907a362a28d76b01919907675af69e56ab27a2`. The default branch's scheduled weekly workflow now independently calls the latest-release reusable workflow; LTS and latest candidate artifacts, target branches and automation PR branches are distinct. PR publication requires successful candidate validation and unchanged source HEAD. No automatic merge.
- Observed feature CI run: https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51028112234 — IN PROGRESS, static check and all three guest jobs started; no pass/fail conclusion available at inspection.
- Observed LTS CI run: https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51028182404 — IN PROGRESS, static check and integration settings job started; no pass/fail conclusion available at inspection.
- Weekly workflow dispatch: NOT RUN. The connector can inspect runs but has no workflow-dispatch action. Run the default-branch Weekly flake lock update workflow manually in GitHub Actions or wait for its configured weekly schedule; verify both independent tracks and candidate PR targets. No dependency PR was created in this implementation session.
- Acceptance status: all runtime and automated test acceptance criteria remain NOT VERIFIED or BLOCKED pending actual results. The historical IPU7 camera package mapping is explicitly blocked for the new target until official package, vendor suite and kernel/module ABI evidence is available. The feature is not safe to deploy on a production host yet.
- Final outcome at inspection: PARTIALLY IMPLEMENTED. No changes to either `flake.lock`, Home Manager state version, desktop configuration or HPC runtime. No PR merged. No production host modified.

### CI correction

- Run 51028288134: signed image checksum and guest boot passed; shell guard parsing and deployment test failed. Removed duplicated guard and restored tab-delimited read. Regression tests and guest provisioning remain unverified pending rerun.
