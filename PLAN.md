# PLAN.md — Kubuntu release tracking and validated upgrade promotion

## Goal

Make this repository continuously aware of the latest stable Kubuntu release and make moving the workstation fleet to that release a repeatable, evidence-led process.

The repository must distinguish three things:

1. **Latest available release** — the newest generally available Kubuntu release discovered from authoritative upstream metadata.
2. **Candidate release** — a newer release that this repository is actively evaluating.
3. **Supported repository baseline** — the release on which normal deployment, provisioning and acceptance have passed and which the repository is currently willing to manage.

A release is not safe merely because it exists, because its packages install, or because Nix evaluates. A candidate becomes the supported baseline only after release-specific integration gates and required owner/live-host acceptance pass.

The first candidate is **Kubuntu 26.10 (Stonking Stingray)**, the latest stable Kubuntu release identified on 20 December 2026. The current supported baseline remains Kubuntu 26.04 LTS until the new gates prove 26.10 and it is explicitly promoted.

## Decisions and constraints

- Track the latest stable, generally available Kubuntu release, including interim releases; do not silently prefer an older LTS over a newer GA release.
- Always report release type (LTS or interim), release date, standard support end date, current support status and the next required upgrade horizon. Make interim releases' shorter support window prominent.
- Keep the operating-system release upgrade **external and administrator-controlled**. The repository provides readiness checks, instructions, evidence and post-upgrade validation, but no unattended `do-release-upgrade`, release-upgrader invocation, OS image replacement, reboot or production-host upgrade.
- Keep normal `scripts/update` semantics separate from release migration. It remains a repository fast-forward plus the existing conservative package upgrade and apply sequence; it must never move a host between Ubuntu releases.
- Keep the current supported baseline unchanged while a candidate is under test. Discovery or CI success alone must not change the production version guard.
- Promotion requires explicit owner approval after candidate integration and live acceptance evidence is reviewed. Do not auto-merge a promotion PR.
- Do not combine OS migration with routine Nix flake input updates. Preserve `flake.lock` unless an independently justified compatibility change is needed. Do not change `home.stateVersion` as part of OS migration.
- Preserve the Kubuntu/Ansible/Home Manager ownership boundaries in `AGENTS.md`. BMRC HPC is not a Kubuntu desktop host and must not be subjected to OS release migration or desktop integration gates.
- Keep all three desktop profiles in scope: `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1`. Mark tests requiring physical hardware or a graphical Plasma session as unverified until run on the relevant machine.
- Do not overwrite or delete user data, secrets, local machine configuration or legacy artifacts automatically.

## Repository baseline and current coupling

At investigation time, branch `kubuntu` was at `dd3bbdee9d222e03db34635583ac4e8a36fbd12f`. It targets Kubuntu 26.04 LTS (Ubuntu codename `resolute`) and has explicit 26.04 checks in:

- `scripts/bootstrap`
- `scripts/apply`
- `scripts/update`
- `scripts/upgrade-system`
- `scripts/check-kubuntu`
- `ansible/site.yml`
- `scripts/test-deployment.py` and `scripts/test-system-upgrade.py` fixtures
- `.github/workflows/check.yml` and `.github/workflows/update-flake.yml`
- `README.md`, `docs/kubuntu-migration.md`, `docs/architecture.md`, `docs/validation.md`, `docs/flake-updates.md` and `docs/application-modules.md`

The Ansible playbook and documentation also use release-specific APT suites for vendor repositories, including Tailscale, KDE Rounded Corners and Dell OEM provisioning. The package baseline and file/service assertions in Ansible and `scripts/check-kubuntu` are specific to the current Kubuntu/Plasma release.

The current Plasma compatibility evidence targets Plasma 6.6 / Qt 6.10 and includes one deliberately Nix-managed native extension (Panel Colorizer). Its actual loading is a mandatory live check; Nix evaluation and generic CI do not prove compatibility with the distro Plasma process.

Existing deployment semantics are intentionally conservative. `scripts/upgrade-system` runs `apt-get --no-remove upgrade --with-new-pkgs`; it is not a release upgrader. `scripts/apply` performs preflight, Ansible, Home Manager activation and postflight. Preserve these safety properties.

## Desired design

### 1. One explicit release policy and baseline manifest

Introduce a machine-readable release policy, proposed path:

- `.github/kubuntu-release-policy.yml`

It should contain:

- tracking channel: `latest-stable` (a future opt-in `latest-lts` policy may be added, but is not the default);
- supported baseline: version, Ubuntu codename, release type, release date and support-end date;
- candidate: version, codename, release type, release date and support-end date, or null;
- architecture and supported desktop-host profiles;
- promotion state and the evidence/approval reference for the currently supported baseline;
- authoritative metadata source identifiers/URLs and last successful discovery timestamp.

Do not duplicate a second hand-maintained production version constant in scripts. This manifest is the source of truth for the repository's supported baseline; scripts and CI consume it through a small, tested parser or generated environment values.

Latest discovered release must not overwrite the supported baseline. Candidate discovery updates candidate state only. Promoting a candidate is a distinct reviewed change that updates the supported baseline after acceptance.

### 2. Authoritative release discovery

Add a small, read-only release discovery utility, proposed path:

- `scripts/kubuntu-release-status`

It should provide machine-readable output and a human-readable summary showing latest stable Kubuntu release, version/codename, LTS/interim classification, release date, standard support end date, current support status, official upgrade-path availability, current repository baseline and any candidate under evaluation.

Use authoritative upstream sources, prioritising Ubuntu machine-readable metadata (for example `meta-release` and `meta-release-lts`) together with official Kubuntu release announcements/notes for Kubuntu-specific availability and edition confirmation. Verify current upstream formats and semantics before implementation. Do not use a third-party news page as the sole source of truth.

The utility must distinguish GA stable releases from development, daily, beta, RC, EOL and withdrawn releases; handle interim and LTS channels without confusing LTS-only metadata with the latest overall release; validate version, codename, release date and support dates; and report indeterminate/error states on missing, conflicting, stale or unreachable metadata. Never guess or silently downgrade. Use HTTPS, bounded timeouts, clear diagnostics, deterministic exit codes and fixture/input overrides for offline tests.

It must never run APT, change package sources, mutate the manifest or invoke an OS upgrader.

Official starting references:
- https://changelogs.ubuntu.com/meta-release
- https://changelogs.ubuntu.com/meta-release-lts
- https://kubuntu.org/news/
- https://kubuntu.org/download/

### 3. Scheduled tracking and candidate creation

Add a dedicated workflow:

- `.github/workflows/track-kubuntu-release.yml`

Run weekly and on `workflow_dispatch`. Its responsibility is discovery and reporting, not production migration.

Expected flow:

1. Check out the supported branch and read the policy manifest.
2. Run release discovery and validate metadata.
3. Compare latest stable GA with supported baseline and any existing candidate.
4. If there is no newer eligible release, publish a concise status summary and exit successfully.
5. If a newer eligible release exists, create or update a dedicated candidate branch/PR containing candidate metadata and discovery evidence. Do not modify the supported baseline.
6. Include release type, support horizon, upstream release notes, official upgrade-path evidence, differences from the current baseline and source uncertainty in the PR body.
7. Avoid duplicate PRs and fresh PRs for an unchanged candidate.
8. Use least-privilege permissions. Discovery must not receive production secrets, cache write credentials or deployment credentials.

If official metadata cannot establish stable availability or a supported upgrade path, publish a warning/status artifact rather than a candidate promotion PR. Do not infer availability from an Ubuntu runner image label.

### 4. Release-specific compatibility and integration validation

Extend native validation and Kubuntu integration so a candidate can be tested independently of the production baseline.

The candidate integration environment must be a clean, disposable Kubuntu environment built from the candidate's actual Ubuntu archive/codename and Kubuntu desktop packages. Select and document a reproducible environment strategy before implementation. Check availability of a native GitHub-hosted runner image first; if unavailable or not a reliable Kubuntu test environment, use a pinned official Ubuntu cloud image or Kubuntu installation image under a VM strategy. Do not silently substitute another Ubuntu suite and label it Kubuntu.

Candidate gates:

1. Verify OS identity, version, codename, architecture and installed Kubuntu desktop metapackage.
2. Run the full Ansible playbook against all three desktop host profiles using the existing disposable inventory and dummy CI variables. Never expose production Ansible Vault or real credentials.
3. Verify external APT sources and signing-key handling on the candidate suite. A third-party repository that does not publish a compatible suite is a recorded blocker, not a reason to force an older suite or trust an unsigned source.
4. Run read-only Kubuntu preflight and all applicable post-provisioning checks.
5. Run static checks, shell/Python tests, Nix evaluation/builds for all four Home Manager configurations, `nix flake check`, formatting and linting.
6. Validate candidate Plasma, Qt, KDE Frameworks, KWin, SDDM, portals, PAM, Wayland session and package/file assumptions against the actual candidate archive.
7. Validate data-only extensions and native extension build/load compatibility. A successful build is not a live-load result.
8. Publish human- and machine-readable evidence per host profile, including skipped hardware gates and exact versions tested.

Candidate validation is an additional lane, not a replacement for the supported-baseline lane. Keep routine flake-update PRs and OS release-candidate PRs logically separate.

If a candidate environment cannot be reproduced reliably in CI, mark the gate blocked and require a documented alternative test; do not report green based only on package metadata or a partial chroot.

### 5. Promotion is explicit and evidence-backed

A candidate may be marked **proven in CI** only when all required candidate integration jobs pass. It may be marked **proven on hardware** only after owner-run live acceptance on the relevant physical hosts.

Promotion requires:

- official release and supported upgrade path confirmed;
- candidate CI integration passed for all three desktop profiles;
- release-specific third-party repositories and package baselines compatible;
- live Plasma Wayland, SDDM login, lock/unlock, panels, shortcuts, virtual desktops and extension behaviour accepted;
- host-specific GPU, IPU7 camera, convertible sensor/rotation and power checks passed on applicable hardware or explicitly recorded as accepted limitations;
- support end date and next upgrade horizon understood;
- explicit owner approval.

The promotion PR updates the supported baseline in the policy manifest and changes the release assertions used by deployment/preflight. It also updates the release compatibility record and migration documentation. No workflow auto-merges the PR. Link candidate evidence from the promotion PR and committed validation record.

### 6. External OS release upgrade and readiness workflow

Add the administrator-controlled procedure:

- `docs/kubuntu-release-upgrades.md`

It has three operator stages.

**Before the OS upgrade**
- Run repository release-status and readiness checks.
- Confirm installed version/codename, candidate approval, supported upgrade path and available support window.
- Require a tested, restorable backup of home data, application profiles, local configuration and critical secrets, plus recovery media and a working second-admin/TTY path.
- Record installed APT packages and third-party sources; inspect PPAs, OEM sources, holds, pinned packages, drivers and DKMS modules for candidate compatibility.
- Ensure normal package updates are complete, package manager is healthy, disk space is sufficient and no reboot is pending.
- Stop with actionable instructions when a prerequisite is missing. Do not mutate sources or remove packages automatically.

**During the OS upgrade**
- The administrator follows official Kubuntu/Ubuntu release-upgrade instructions for the confirmed supported path.
- The repository does not invoke or supervise the release upgrader and does not automate reboot or confirmation.
- Keep recovery instructions accessible offline.

**After the OS upgrade**
- Confirm `/etc/os-release`, codename and desktop session before deployment.
- Check external repository suites and package-manager health.
- Run repository preflight in non-mutating mode.
- Deploy the branch whose supported-baseline manifest matches the installed release; do not deploy an unpromoted candidate branch.
- Run Ansible and Home Manager activation, reboot/log out where requested, then run postflight and graphical/hardware acceptance.
- Record actual package/runtime versions and results in the validation record.

OS release upgrade rollback is not Home Manager generation rollback. Document clean-install-and-restore recovery and APT rollback limits. Never imply that reverting a Nix generation restores kernels, bootloader, firmware, SDDM/PAM, APT state or the old OS release.

### 7. Make version-dependent checks consume the manifest

After the candidate is proven and policy design is stable, refactor hard-coded release checks to consume the supported baseline:

- `scripts/bootstrap`
- `scripts/apply`
- `scripts/update`
- `scripts/upgrade-system`
- `scripts/check-kubuntu`
- `ansible/site.yml`
- `scripts/test-deployment.py`
- `scripts/test-system-upgrade.py`
- `.github/workflows/check.yml`
- `.github/workflows/update-flake.yml`

Keep fail-closed behaviour: unsupported version/codename must not proceed into Ansible/Home Manager activation. Check numeric version, Ubuntu codename, architecture and host identity.

Use one tested interface for shell and Ansible rather than duplicating YAML parsing logic in entrypoints. Validate that CI and local scripts read the same baseline. Deployment scripts accept only the promoted supported baseline, never the latest discovered candidate.

Update release-specific Ansible assumptions in `ansible/site.yml` and imported tasks:
- refresh required Kubuntu package set from candidate archive;
- verify expected file paths, services, session entries, SDDM/PAM and systemd behaviour;
- validate Tailscale, Rounded Corners and Dell OEM repository definitions/signing keys for candidate;
- validate GPU, camera, TLP, Apptainer and sensor tasks against actual host profiles;
- preserve fail-closed guards for missing hardware and retired Nix-Plasma artifacts.

Keep BMRC HPC composition and scripts independent of the Kubuntu baseline manifest. Its tests must continue to pass unchanged unless a truly shared Nix compatibility issue is demonstrated.

### 8. Documentation and release status visibility

Update:

- `README.md` — show latest discovered release, supported repository baseline, candidate status, support horizon and operator route to check status.
- `docs/kubuntu-migration.md` — retain historical 26.04 migration context where useful, but make currently supported release explicit and link to the new release-upgrade runbook.
- `docs/architecture.md` — document release manifest, metadata ownership, promotion flow and test boundaries.
- `docs/validation.md` — record candidate versions, exact package/runtime versions, CI evidence, hardware acceptance and blockers.
- `docs/flake-updates.md` — distinguish OS candidate validation from routine Nix dependency updates.
- `AGENTS.md` — explain manifest source of truth, release tracking process, promotion rule and prohibition on automatic OS release upgrades.
- `.github/kubuntu-integration-inventory.yml` — preserve disposable per-host coverage and ensure candidate tests use no production credentials.

The repository should make status easy to answer with one command and a GitHub Actions/PR view. A reader must be able to tell what the latest Kubuntu release is, what this repository currently supports, what is being tested, why a candidate is blocked, and which evidence is required for promotion.

## Implementation sequence

1. **Source and design audit**
   - Confirm official release metadata formats, Kubuntu release availability, support dates and upgrade-path semantics.
   - Inventory release-specific literals, suites, package assumptions, workflows and tests.
   - Prove candidate CI environment strategy on the current 26.10 target before depending on it.
   - Record initial state as supported 26.04 / candidate 26.10.

2. **Release policy and read-only discovery**
   - Add policy manifest and `scripts/kubuntu-release-status`.
   - Add fixture-driven tests for LTS/interim, stable/pre-release, EOL/unsupported, malformed metadata, no newer release, source disagreement, missing fields, network failure and upgrade-path absence.
   - Ensure this stage cannot mutate repository or host.

3. **Automated release tracking**
   - Add scheduled/manual workflow.
   - Create/update candidate PR without changing supported baseline.
   - Test idempotency, duplicate suppression, API failure behaviour, permissions and unchanged-candidate behaviour.

4. **Disposable candidate integration**
   - Build 26.10 test environment from actual official release.
   - Run all three Ansible host profiles with disposable variables.
   - Add package/source/version/Plasma checks and candidate evidence reporting.
   - Preserve supported-baseline CI lane.

5. **Compatibility and live acceptance**
   - Resolve archive/package/source incompatibilities.
   - Validate Plasma 6.7 / Qt 6.11 and every extension, especially Panel Colorizer's native plugin.
   - Run graphical and physical-host acceptance; record hardware-specific results and limitations.
   - Do not promote while a required gate is blocked or assumed.

6. **Promotion and baseline refactor**
   - After explicit owner approval, update supported baseline to 26.10 in the manifest.
   - Refactor scripts, Ansible and workflows to consume the manifest.
   - Update fixtures and fail-closed regression tests.
   - Keep Nix pin changes separate and justified.

7. **Operator runbook and status surface**
   - Add external release-upgrade readiness/procedure documentation.
   - Update repository docs and release status command output.
   - Verify clean 26.10 installation and documented 26.04-to-26.10 external upgrade path where practical.
   - Confirm the next scheduled discovery identifies a future GA release without altering supported baseline.

## Validation and acceptance criteria

- [ ] A read-only command reports latest stable Kubuntu release, release type, codename, release date, support end, supported baseline and candidate state.
- [ ] Release discovery uses authoritative upstream sources, handles LTS and interim releases, and fails safely on missing/conflicting/stale metadata.
- [ ] Weekly and manual GitHub Actions tracking runs reliably and does not require production secrets.
- [ ] A newly discovered release creates or updates a candidate PR without changing supported baseline.
- [ ] Candidate CI tests an actual Kubuntu environment from candidate release archive and covers all three desktop host profiles using disposable test credentials.
- [ ] Existing baseline validation remains in place and Nix flake-update automation remains separate.
- [ ] External APT sources, package baselines, SDDM/PAM, Plasma/Qt/KWin, Wayland and extension compatibility are evidenced for candidate.
- [ ] Hardware-dependent results are explicitly marked passed, failed, skipped or unverified; generic CI never claims live graphical or hardware success.
- [ ] Promotion cannot happen solely because discovery or CI succeeded; explicit owner approval and recorded live acceptance are required.
- [ ] Normal deployment scripts accept only the promoted baseline, not the latest discovered candidate.
- [ ] Normal update/apply never invokes a distribution release upgrader and never reboots automatically.
- [ ] Runbook covers backup, readiness, external upgrade, post-upgrade deployment and recovery boundaries.
- [ ] BMRC HPC remains separate and all HPC configuration/tests continue to work.
- [ ] `scripts/check`, shell/Python tests, `nix flake check`, Nix formatting, Ansible checks and candidate integration pass as applicable.
- [ ] Documentation accurately identifies what has and has not been tested.

## Explicit non-goals

- Automatically upgrading production workstations or rebooting them.
- Automatically promoting or merging a release candidate.
- Treating successful package installation, Nix build or headless Ansible as proof of live Plasma compatibility.
- Migrating BMRC HPC to Kubuntu or changing its native cluster runtime.
- Combining OS release migration with a broad Nix dependency refresh or unrelated desktop changes.
- Removing third-party repositories, kernel packages, drivers, local configuration or user data without explicit review.

## Initial candidate context: Kubuntu 26.10

- Current repository baseline at investigation: Kubuntu 26.04 LTS / `resolute`.
- Initial candidate: Kubuntu 26.10; confirm the Ubuntu codename from official release metadata during implementation rather than hard-coding an unverified value.
- Release type: interim, not LTS; its shorter support lifecycle must be visible in status output and the candidate PR.
- Upgrade execution: external administrator-controlled process.
- Promotion: blocked until candidate integration and required live-host acceptance are recorded and the owner explicitly approves.
- Official starting references:
  - https://kubuntu.org/news/kubuntu-26-10-release-notes/
  - https://lists.ubuntu.com/archives/ubuntu-announce/2026-December/000331.html
  - https://changelogs.ubuntu.com/meta-release
  - https://changelogs.ubuntu.com/meta-release-lts

This plan describes the repository feature and its implementation. It does not itself perform an operating-system release upgrade or claim that Kubuntu 26.10 is already proven on the repository's physical hosts.
