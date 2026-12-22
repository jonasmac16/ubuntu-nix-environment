# Automated flake updates

## Configured-release CI (candidate implementation)

Push/PR validation runs static Nix checks and a disposable official Ubuntu cloud-image guest per desktop profile. The guest image is selected from `kubuntu-settings.yml`, verified against signed checksums, and its OS identity is checked before installing and verifying `kubuntu-desktop`. The weekly latest-release workflow validates the exact candidate lock in the same guest matrix before creating a PR against `feat/kubuntu-release-tracking`, using a separate automation branch. The default-branch scheduler calls this workflow independently of the LTS update. The LTS CI uses its own release settings and native runner, and retains its separate automation PR branch. No live Plasma or physical hardware claim is made. Initial CI runs have started; successful validation and weekly execution remain unverified.

## Historical LTS workflow description

The .github/workflows/update-flake.yml workflow runs every Sunday at
04:00 UTC and can also be started manually with the GitHub Actions
"Weekly flake lock update" workflow.

It performs these steps in order:

1. Checks out the default branch and runs nix flake update.
2. Runs scripts/check against the updated lock. This runs repository
   static validation and nix flake check, including Home Manager activation
   package builds for all three configured hosts.
3. Transfers that exact lock file to a separate GitHub-hosted
   ubuntu-26.04 VM. The VM receives the latest Ubuntu 26.04 archive
   updates, installs the Kubuntu desktop meta-package, and selects SDDM.
4. Runs the complete Ansible playbook separately against all three inventory
   host profiles, using a temporary CI inventory and disposable test
   provisioning variables. The production encrypted Vault is never read.
5. Runs the read-only Kubuntu preflight after Ansible convergence.
6. Only after every stage passes, creates or updates the
   automation/update-flake-lock pull request. The PR contains only
   flake.lock.

The Ansible integration is a headless Kubuntu-equivalent environment: the
GitHub-hosted runner is an Ubuntu 26.04 VM upgraded from the current archive,
with the Kubuntu desktop stack installed. SDDM is enabled but not launched
because the runner has no graphical display. This exercises package
transactions, service enablement, repository configuration, SSH host
rendering, network profile creation, TLP, Tailscale, Apptainer, sensor-service
installation, and the other non-graphical tasks in the playbook.

The laptop-xps IPU7 camera play remains hardware-gated. CI deliberately omits
camera_profile because the ephemeral VM has no Intel IPU7 PCI controller;
the production playbook's fail-closed hardware assertions must not be bypassed
or mocked. The 2-in-1 sensor package task runs, but actual accelerometer and
screen-rotation behaviour cannot be tested without that hardware.

The integration VM copies the checkout into /home/jonas/ubuntu-nix-environment
for the unprivileged Ansible/Nix user. The original GitHub checkout remains
owned by the runner for the PR action. Dummy SSH, Wi-Fi, VPN and Tailscale
variables are created in RUNNER_TEMP and copied into the CI user's home. No production Vault key, ciphertext or credential is
available to the workflow. It does not join a real Wi-Fi network, VPN or
tailnet.

A passing workflow therefore confirms the updated lock builds on all three
hosts and that the applicable Ansible provisioning converges on an up-to-date
Kubuntu 26.04 desktop stack. It does not certify a live Plasma Wayland session,
camera functionality, GPU acceleration, or physical laptop power/sensor
behaviour. The workflow never upgrades or activates a production machine and
never merges automatically.


## Cachix binary cache

The repository uses the public Cachix cache named `ubuntu-nix-environment`.

- Native validation configures the cache as a read-only substituter for all
  builds. Pull-request runs never receive the cache write token. Trusted
  pushes to `kubuntu` explicitly upload only the three Home Manager
  activation-package roots and their runtime closures.
- The weekly updater also builds all three configurations, then explicitly
  uploads those same deployable runtime closures. PR creation remains gated
  on the subsequent Kubuntu integration job succeeding.
- Each host has a Cachix pin named `home-manager-<host>`, retaining its two
  most recent activation-package revisions. Pins protect those roots and
  their runtime dependency closures from Cachix garbage collection.
- The upload token is only passed to trusted pushes and updater runs on
  `kubuntu`. Pull-request and Kubuntu integration builds use Cachix only as
  a public, read-only substituter.
- The separate Kubuntu integration job configures Cachix read-only. It can
  download previously built paths without receiving write credentials.
- GitHub repository settings must contain the Actions secret
  `CACHIX_AUTH_TOKEN`, scoped to this cache with write access.

The action is pinned to the v17 commit
`38b082610b782e7e93e209c35fd730d399dee866` and runs with automatic uploads
disabled. `scripts/cache-home-manager-closures` resolves each activation
package using the current locked flake, uploads that root with `cachix push`,
and updates its per-host rolling pin with `--keep-revisions 2`. Cachix
uploads the runtime closure of each root, skips paths already available in
the cache or its upstreams, and deduplicates shared dependencies.

Unpinned historical outputs are eligible for Cachix's normal account-level
garbage collection when the storage limit is reached; pins retain the latest
two deployable revisions per host. Existing cache contents are not deleted
by this workflow. Cachix may therefore take time to reclaim older data, and
the total cache size can still exceed the three-root footprint when several
pinned closures share dependencies or large applications.

Host-side cache consumption is configured by Ansible using the verified public signing key in `vault_cachix_public_key`. See [Vault setup](vault.md#host-cachix-cache). No write token is installed on hosts.

## Updating a deployed host

Run `./scripts/update` as `jonas` on a supported host. It requires a clean `feat/kubuntu-release-tracking` checkout, fetches and fast-forwards from origin, runs Kubuntu preflight, refreshes APT and previews then installs upgrades with `--no-remove --with-new-pkgs`, and invokes the full apply. APT may hold back packages requiring removals; no release upgrade, autoremove, automatic reboot or local flake update is performed. The committed branch is consumed, not a pending weekly PR; the script does not independently verify GitHub CI status. A failure stops later stages but does not roll back completed Git or APT changes. Review the existing KWin compatibility guard and reboot if required.


## Relationship to routine system deployment

The weekly integration workflow's full upgrade occurs in its disposable
Ubuntu 26.04 VM before Kubuntu installation. It then executes the Ansible
playbook directly for each profile; it does **not** call `scripts/apply` and
therefore does not validate the wrapper's default-upgrade sequencing,
command-line parser or reboot gates.

On a workstation, a full `scripts/apply [host]` performs the conservative
APT upgrade before Ansible and Home Manager. `scripts/update` fast-forwards
the clean `feat/kubuntu-release-tracking` checkout and delegates to apply exactly once. The
`--skip-system-upgrade` option is a deliberate full-apply exception, while
`--check --diff` and `--home-only` never perform the general APT upgrade.
No CI gate is required by the wrapper; routine updates should follow a
successful native validation run and the appropriate Kubuntu integration
evidence.

The integration runner may have different archive phasing and package
availability from a workstation. Installed version diagnostics are
informational and must not be interpreted as exact version equality or live
Plasma certification. The CI workflow does not publish a production host
identity, vault secret or physical machine identifier.
