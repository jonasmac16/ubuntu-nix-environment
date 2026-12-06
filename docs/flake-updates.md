# Automated flake updates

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

- Native validation configures the cache as a substituter for all runs.
  Pull-request runs are read-only and never receive the cache write token.
  Pushes to the trusted `kubuntu` branch receive `CACHIX_AUTH_TOKEN` and
  upload newly built Nix paths as builds complete.
- The weekly updater configures the write cache before `scripts/check`, so
  the three Home Manager activation-package builds are uploaded as they are
  produced. PR creation remains gated on the subsequent Kubuntu integration
  job succeeding. The token is only passed when the workflow runs on
  `kubuntu`.
- The separate Kubuntu integration job configures Cachix read-only. It can
  download previously built paths without receiving write credentials.
- GitHub repository settings must contain the Actions secret
  `CACHIX_AUTH_TOKEN`, scoped to this cache with write access.

The action is pinned to the v17 commit
`38b082610b782e7e93e209c35fd730d399dee866`. Cachix's daemon-mode post-build
hook uploads paths built during the CI job; pre-existing paths substituted
from upstream binary caches are not re-uploaded by that hook.

This change configures CI caching only. Client-side Nix daemon trust for the
three Kubuntu machines is a separate Ansible configuration step and must
include the cache's public signing key before local deployments can consume
the cache directly.
