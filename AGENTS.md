# Repository Instructions

This repository is a public, reproducible Ubuntu 26.04 workstation configuration. Check manifests, scripts, and CI for the authoritative workflow; do not invent commands or structure when those sources exist.

## Ownership

- Ansible owns system/root concerns: Ubuntu packages, users/groups, `/etc`, system services, PAM/login, SDDM, hardware, networking, storage, and security policy.
- Nix/Home Manager owns user-space packages and configuration: applications, shell, Git/SSH, editors, Plasma/KWin, GTK/XDG settings, dotfiles, user services, and user environment variables.
- Prefer a native Home Manager module, then `home.packages` or declarative files/services. Do not install the same application through both apt and Nix without a documented reason.
- Keep common modules portable; isolate host-specific hardware, outputs, mounts, and workarounds in the relevant host/profile.

## Nix And Deployment

- Use flakes with a committed `flake.lock`; normal apply operations must not update the lock file. Dependency updates are explicit separate changes. If the lockfile is not yet present, create it as setup work before relying on reproducibility.
- Track the repository’s pinned `nixpkgs-unstable` input and keep `home.stateVersion` explicit. Changing a state version is a migration, not a routine update.
- Ansible is run locally on the target host. Keep bootstrap and apply paths transparent, idempotent, and based on plain shell scripts rather than a new task-runner framework.
- Verify version-sensitive Nix, Home Manager, Ansible, or application options against the pinned/current upstream behavior instead of relying on memory.

## Secrets

- Never commit passwords, tokens, keys, Bitwarden exports/sessions, `.env` secrets, or decrypted credentials. `.gitignore` is not a security boundary.
- Bitwarden Cloud and the official `bw` CLI are the secret authority. Commit references and consumer configuration only; retrieve secrets at runtime, never during Nix evaluation.
- Keep materialized credentials ephemeral and restrictive, preferably under `$XDG_RUNTIME_DIR`. CI must not require production vault access.

## Desktop And Hardware

- The graphical stack is Ubuntu SDDM followed by Nix Plasma Wayland with Kröhnkite and Wofi. Ansible owns login/PAM infrastructure; Home Manager and plasma-manager own Plasma and desktop configuration. Keep Plasma, Qt and compiled widgets on one Nixpkgs pin; do not load Nix plugins into Ubuntu Plasma.
- Prefer the official Dracula theme where available, configured declaratively. Do not sacrifice reliability, accessibility, or functionality for theming.
- Confirm actual hardware before adding graphics, laptop, touchscreen, convertible, or Wayland workarounds. Never move a host-specific workaround into common configuration without evidence.

## Changes And Verification

- Make the smallest coherent change, preserve existing composition, and avoid speculative abstractions or broad package lists.
- Before editing, inspect relevant repository instructions and executable configuration. After editing, run the strongest applicable formatter, syntax check, lint, Nix evaluation/build, Ansible check, and runtime/idempotence verification available in the repository.
- Inspect the final diff and report checks that were not run. Do not silently change unrelated files or claim validation that was not executed.
