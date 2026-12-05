# Automated flake updates

The `.github/workflows/update-flake.yml` workflow runs every Sunday at
04:00 UTC and can also be started manually with **Actions → Weekly flake
lock update → Run workflow**.

It performs these steps in order:

1. Checks out the default branch.
2. Runs `nix flake update` to refresh all locked inputs.
3. Runs `scripts/check` against the updated lock. This runs the repository's
   static validation and `nix flake check`, including Home Manager activation
   package builds for all three configured hosts.
4. Only when validation succeeds, creates or updates the
   `automation/update-flake-lock` pull request. The PR contains only
   `flake.lock`.

The workflow does not run Ansible, update Kubuntu APT packages, or activate
configurations on production machines. Its successful result therefore means
the refreshed lock passes the repository's static checks and Nix builds; it
does not certify a live Kubuntu Plasma session, OEM camera, GPU, power
management, or other host-specific runtime behavior.

Scheduled workflows are started by GitHub only from the repository's default
branch. Merge this workflow into the default branch to enable the weekly
schedule. Manual dispatch is also available from the Actions tab once GitHub
recognises the workflow.
