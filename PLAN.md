# PLAN.md — Kubuntu 26.10 workstation configuration branch

## Goal

Establish this feature branch as a working version of the repository that can be installed **on top of a fresh, already-installed Kubuntu 26.10 desktop**.

The deliverable is a coherent, tested repository branch whose bootstrap, preflight, Ansible provisioning, Home Manager activation and postflight checks work against Kubuntu 26.10 on the repository's supported desktop host profiles.

This is a repository/configuration compatibility task. It is not an operating-system release-upgrade project.

At the end of the work, an administrator should be able to install Kubuntu 26.10 separately, check out this branch, follow the repository's documented bootstrap and apply procedure, and deploy the workstation configuration without manually patching scripts or configuration files.

## Scope and fixed decisions

- Target exactly **Kubuntu 26.10 (amd64)** on a fresh desktop installation.
- Keep the 26.10 operating system installation external to this repository. Do not implement or invoke `do-release-upgrade`, automate an OS installation, repartition disks, reboot, or upgrade a production host.
- Make the smallest coherent changes needed for this branch to bootstrap, validate and deploy on Kubuntu 26.10.
- Keep the existing workstation architecture: Kubuntu owns the OS and Plasma runtime; Ansible verifies distro prerequisites and provisions justified host extras; Nix/Home Manager owns user-space applications and configuration.
- Preserve the three desktop host profiles: `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1`.
- Keep `bmrc-hpc` independent. Do not add it to the Kubuntu Ansible inventory or change its cluster runtime.
- Keep `kubuntu` (the existing 26.04 baseline branch) unchanged. This feature branch is specifically for Kubuntu 26.10 installation and validation; do not introduce a generic latest-release mechanism or claim this branch supports 26.04.
- Do not add scheduled release discovery, release candidate PR automation, baseline promotion machinery, or automated fleet upgrade tooling.
- Keep Nix dependency updates separate from the OS compatibility work. Preserve `flake.lock` unless a specific 26.10 compatibility failure demonstrates that a pin must change. Explain and validate every required pin change.
- Do not change `home.stateVersion` as part of this work.
- Never claim graphical or physical-hardware compatibility from Nix evaluation or headless CI alone.
- Do not automatically delete files, remove repositories, change drivers, replace PAM/SDDM configuration, or alter user data.

## Repository baseline and known 26.04 coupling

The feature branch was created from `kubuntu` at commit `dd3bbdee9d222e03db34635583ac4e8a36fbd12f`. The current repository targets Kubuntu 26.04 / Ubuntu `resolute`.

The following areas currently enforce or encode the 26.04 baseline and must be reviewed:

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

The Ansible playbook and documentation also contain suite-specific external APT sources, including Tailscale, KDE Rounded Corners and Dell OEM provisioning. The required Kubuntu packages, expected file paths, services, SDDM/PAM checks and Plasma runtime assumptions were validated against the 26.04 archive and need revalidation against 26.10.

The current Plasma evidence targets Plasma 6.6 / Qt 6.10 and includes one deliberately Nix-managed native extension (Panel Colorizer). Its successful build does not prove that the distro Plasma process can load it. Live testing is required on the target 26.10 desktop.

## Implementation plan

### 1. Confirm the Kubuntu 26.10 base

- Verify the official Kubuntu 26.10 release identity, Ubuntu codename, architecture, release notes and archive availability.
- Install a clean Kubuntu 26.10 amd64 desktop in a disposable VM for initial integration work.
- Record the actual versions of Plasma, Qt, KDE Frameworks, KWin, SDDM, kernel and key desktop packages in the validation record.
- Check whether a standard `kubuntu-desktop` installation provides all the packages and distro-owned files the repository requires.
- Check the supported release-upgrade route only as contextual documentation; do not implement or execute it.

Do not guess or carry forward the Ubuntu codename, package versions or archive suite from the 26.04 configuration. Derive and verify these from the actual 26.10 release and package metadata.

### 2. Make bootstrap and deployment accept Kubuntu 26.10

Review the hard-coded OS guards and update them so this branch accepts the intended Ubuntu 26.10 base and rejects unsupported versions/codenames.

At minimum, inspect:

- `scripts/bootstrap`
- `scripts/apply`
- `scripts/update`
- `scripts/upgrade-system`
- `scripts/check-kubuntu`
- `ansible/site.yml`

Check both the numeric OS version and Ubuntu codename, along with architecture and local-host identity. Keep fail-closed behaviour: if the host is not the expected Kubuntu/Ubuntu 26.10 amd64 installation, deployment must stop before Ansible or Home Manager activation.

Normal package update behaviour must remain conservative. `scripts/upgrade-system` must continue to perform only the repository's existing package-upgrade transaction; it must never become a distribution release upgrader.

### 3. Adapt and verify Ansible provisioning

Review the full playbook and all imported tasks against the 26.10 archive and supported host hardware.

- Revalidate required Kubuntu desktop packages and package names.
- Revalidate distro-owned file paths, systemd services, SDDM selection, PAM, Plasma Wayland session and Qt D-Bus helpers.
- Update external APT suite names only after confirming the relevant vendor repository publishes and supports the 26.10 suite.
- Verify repository signing-key and source configuration remain scoped and secure.
- Check package availability and compatibility for GPU tooling, TLP, Apptainer, camera/OEM packages, convertible sensors and other host-specific tasks.
- Preserve hardware detection and fail-closed guards. Do not mock missing hardware to make CI pass.
- Preserve explicit checks for retired Nix-Plasma artifacts. Do not automatically remove administrator-owned or package-owned files.
- Ensure all three host profiles converge using disposable CI variables, never the production Ansible Vault.

A third-party repository or package that does not support 26.10 must be recorded as a blocker or handled through a narrowly justified alternative. Do not silently use the 26.04 suite on 26.10.

### 4. Validate Plasma, Qt and Home Manager integration

Keep the runtime ownership boundary defined in `AGENTS.md`: Kubuntu supplies Plasma, KWin, Qt, KDE Frameworks, SDDM, PAM, portals and KDE-integrated applications. Home Manager supplies user-space configuration and applications.

Against the actual 26.10 runtime:

- Verify Home Manager and plasma-manager evaluation/builds for all three desktop hosts.
- Verify distro-owned KDE applications resolve to distro binaries and are not duplicated by Nix.
- Check generated startup scripts, Qt/QML environment isolation, portal handling and session variables.
- Validate Plasma panels, desktop layout, wallpapers, theme, shortcuts, virtual desktops and KWin configuration.
- Test data-only extensions (including Nokara, Kröhnkite, Window Title Fork and PlasMusic Toolbar) in a real Plasma Wayland session.
- Build and attempt to load Panel Colorizer against the target runtime. Record the exact result and errors. If it cannot safely load, resolve the incompatibility or treat the extension as a blocker; do not weaken the runtime boundary by injecting a second KDE runtime.
- Verify SDDM login, logout, lock/unlock, screen sharing/portals where applicable, and session restart behaviour.
- Preserve the existing Catppuccin and desktop configuration unless a demonstrated 26.10 compatibility change is needed.

Nix evaluation and CI may establish build compatibility, but live desktop behaviour must be tested separately.

### 5. Update tests and disposable 26.10 integration CI

Make automated validation exercise the 26.10 feature branch rather than only the current 26.04 baseline.

- Update OS-version and codename fixtures in `scripts/test-deployment.py` and `scripts/test-system-upgrade.py`.
- Add positive tests for Kubuntu 26.10 and negative tests for unsupported versions/codenames.
- Ensure the test harness proves a rejected host cannot progress into package mutation, Ansible or Home Manager activation.
- Update `.github/workflows/check.yml` and the Kubuntu integration flow to use an actual 26.10 environment.
- Prefer a native runner image only after confirming its OS identity and Kubuntu package baseline. Otherwise use a reproducible disposable VM built from the official 26.10 image/archive and install the Kubuntu desktop stack.
- Do not label a generic Ubuntu image as Kubuntu without installing and verifying the Kubuntu desktop packages.
- Run Ansible against all three desktop host profiles with the disposable integration inventory and dummy variables.
- Keep secret handling unchanged: CI must not read or decrypt production Vault data.
- Run `scripts/check`, shell/Python tests, Nix formatting, all-host Home Manager builds, `nix flake check` and applicable Ansible syntax/lint checks.
- Publish exact OS/package versions and test results. Mark graphical and physical hardware checks as skipped/unverified in CI rather than passed.

Routine flake update automation should remain logically independent. Do not expand this task into release discovery or automatic candidate creation.

### 6. Document how to install this branch on Kubuntu 26.10

Update `README.md` and the relevant migration/architecture/validation documentation so the branch has a clear, reproducible install procedure.

The procedure should assume the administrator has already installed Kubuntu 26.10 and verified a working Plasma Wayland login, administrator access, fallback TTY/second-admin login and recovery backup.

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

Include the actual supported hostnames, prerequisites, Vault requirements, prompts, reboot conditions, login/session requirements, postflight command and known limitations. Do not imply this procedure upgrades Kubuntu itself: it installs the repository configuration on an existing Kubuntu 26.10 system.

Update:
- `README.md` — supported Kubuntu 26.10 installation and deployment path for this branch.
- `docs/kubuntu-migration.md` — distinguish a clean 26.10 installation from the historical 26.04 and retired-architecture procedures.
- `docs/architecture.md` — record the verified 26.10 OS/Plasma runtime and any compatibility decisions.
- `docs/validation.md` — record exact test evidence, host coverage and outstanding live acceptance.
- `docs/application-modules.md` — update only release-specific package/repository references that were verified.
- `docs/flake-updates.md` — keep routine Nix dependency updates separate from OS compatibility.
- `AGENTS.md` — make the branch's 26.10 target and runtime ownership constraints explicit where appropriate.

Avoid editing unrelated application settings, shell aliases, desktop preferences or HPC configuration.

## Validation and acceptance criteria

- [ ] A clean Kubuntu 26.10 amd64 VM or machine is available and its OS identity/codename is recorded.
- [ ] The feature branch can be cloned on that clean Kubuntu 26.10 installation.
- [ ] `scripts/bootstrap` succeeds on the target OS and verifies the Nix daemon/profile correctly.
- [ ] `scripts/check` passes with the branch's locked dependencies.
- [ ] `scripts/apply HOST --check --diff` completes its intended non-mutating Ansible check.
- [ ] Full apply succeeds for each of `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1` in the disposable integration environment, with no production secrets.
- [ ] `scripts/check-kubuntu --preflight` and applicable post-activation checks pass on the target OS.
- [ ] Required Kubuntu packages, external APT repositories, signing keys, service states, SDDM/PAM, Wayland session and file paths are verified against 26.10.
- [ ] Home Manager builds for all three desktop profiles and the separate BMRC HPC profile; `nix flake check` and formatting checks pass.
- [ ] No unintended KDE/Qt/Plasma runtime is introduced into the Nix profile or distro Plasma session.
- [ ] Data-only extensions are tested in the live 26.10 Plasma session.
- [ ] Panel Colorizer's native plugin is tested for actual loading in the live 26.10 session; success, failure or a justified blocker is documented.
- [ ] Host-specific GPU, IPU7 camera, TLP/power and convertible sensor checks are performed on applicable physical hardware or explicitly left unverified.
- [ ] Installation documentation accurately describes installing the repository on an existing 26.10 system and does not claim to upgrade the OS.
- [ ] The `kubuntu` branch remains unchanged by this feature work.

## Explicit non-goals

- Discovering or automatically tracking every future Kubuntu release.
- Scheduled release monitoring or candidate-PR automation.
- A generic supported-release manifest or automatic baseline promotion system.
- Automatically upgrading Kubuntu 26.04 or any other OS release to 26.10.
- Automatically upgrading, rebooting or modifying production workstations.
- Claiming live Plasma or hardware compatibility based only on CI or Nix builds.
- Combining the OS compatibility work with broad Nix dependency updates or unrelated desktop changes.
- Changing the BMRC HPC runtime or its deployment workflow.

## Target summary

- **Branch:** `feat/kubuntu-release-tracking`
- **Install target:** an already-installed, clean Kubuntu 26.10 amd64 desktop.
- **Repository role:** bootstrap, validate and provision the workstation configuration on that OS.
- **OS release upgrade:** external and administrator-controlled; not part of this branch.
- **Current status:** plan only. Kubuntu 26.10 compatibility is not claimed until the acceptance criteria above are evidenced.
