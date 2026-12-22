# Repository Instructions

This repository targets the Kubuntu release in the root `kubuntu-settings.yml`. The settings loader is the single source of release identity; use its JSON or shell interface, never duplicate the active version/codename. A settings change requires official metadata, package/vendor, disposable CI and live desktop compatibility verification before claiming support. Check manifests, scripts, and CI for the authoritative workflow; do not invent commands or structure when those sources exist.

## Ownership

- Kubuntu owns the distribution desktop: OS, kernel, firmware, GPU drivers, udev, PAM, SDDM, systemd system services, NetworkManager, PipeWire, and the complete Plasma workspace (Plasma, KWin, KDE Frameworks, Qt, KIO, KDE portals). Ansible verifies these distro-managed prerequisites and applies only minimal, explicitly justified host extras; it never installs a second desktop runtime or rewrites working distro configuration.
- Nix/Home Manager owns user-space state: independent applications (Firefox, Zotero, Wofi, CLI/developer tools), shell, Git/SSH, dotfiles, fonts, user environment variables, and purely declarative desktop preferences (KConfig files, panels, KWin window rules, global shortcuts, virtual desktops) through plasma-manager.
- Prefer a native Home Manager module, then `home.packages` or declarative files/services. Do not install the same application through both apt and Nix without a documented reason. Konsole, Kate, Dolphin, Spectacle, System Settings and every other KDE-integrated application are Kubuntu packages; their configuration, not their binaries, is managed by Home Manager.
- Add application modules under `home/applications/`, shared bundles under `home/profiles/`, and desktop settings under `home/desktop/`. Use explicit imports and prefer native module options over raw files.
- Keep common modules portable; isolate host-specific hardware, outputs, mounts, and workarounds in the relevant host/profile.

## Desktop Runtime Boundary

- The graphical stack is Kubuntu SDDM followed by the distro Plasma (Wayland) session. Never publish a Nix-built session entry, never modify the distro PAM stack for Nix components, and never inject Nix-built Qt/KF6/Plasma plugins, portals, or runtime paths into distro Plasma processes — with exactly one sanctioned exception recorded below.
- Extensions (KWin scripts, plasmoids, themes) ship as pinned user assets discovered by the distro shell through standard XDG paths. Data-only extensions live under `~/.local/share`. The **only** Nix-managed native extension is Panel Colorizer, by the repository owner's explicit decision (no Kubuntu package exists upstream): its widget package is installed from the pinned Nix source by plasma-manager's panel module, and `home/desktop/startup.nix` wires its QML import path through Plasma's own `plasma-workspace/env` script. Nothing else may grow that script. Any other extension requiring native code must be built against Kubuntu's installed Qt/KF6/Plasma (packaged `.deb`, managed or checked by Ansible) or reported as a blocker. Live loading of the Nix-managed native on the configured target Plasma host is a mandatory verification step, never claimed from CI.
- Nokara (`com.n3thshan.nokara`, pinned revision `bf0d003b856bfdb8b43d6767488e794bfbb03c2d`) is a pinned **data-only** Plasma applet: pure QML/JavaScript with no native library. It replaces the retired Kara applet in the top panel and is installed as user data under `~/.local/share/plasma/plasmoids/com.n3thshan.nokara`; it needs no profile package, no QML import-path entry and no Ansible package. Its imports (`org.kde.taskmanager`, Plasma5Support, KCM, KConfig) are distro-owned and must never be replaced by Nix equivalents.
- `scripts/apply` is preflight → Ansible → pinned Home Manager build/activation → read-only postflight, aborting at each failed stage. `--check` runs the playbook simulation only and never activates Home Manager. `--home-only` skips Ansible but retains preflight, pinned Home Manager activation and postflight; use only after system prerequisites have been provisioned.

## Nix And Deployment

- Use flakes with a committed `flake.lock`; normal apply operations must not update the lock file. Dependency updates are explicit separate changes with a documented reason.
- Track the repository's pinned `nixpkgs-unstable` input and keep `home.stateVersion` explicit. Changing a state version is a migration, not a routine update.
- Ansible is run locally on the target host. Keep bootstrap and apply paths transparent, idempotent, and based on plain shell scripts rather than a new task-runner framework.
- Verify version-sensitive Nix, Home Manager, Ansible, or application options against the pinned/current upstream behavior instead of relying on memory.

## BMRC HPC boundary

- The logical `bmrc-hpc` host is a separate unprivileged CLI-only Home Manager
  composition; never import the desktop profile or add it to Ansible inventories.
- Use only the dedicated HPC scripts and approved cluster storage/runtime.
  No sudo, APT, system services, login-shell changes or forced dotfile replacement.
  Native Slurm, modules, Git, tmux and Apptainer remain authoritative; scientific
  environments are external shared Conda environments.
- Preserve the pinned launcher digest and explicit local identity. Never commit
  real account paths or settings. No scheduler polling from prompt startup.
- Managed interactive sessions hold shared POSIX locks and mount the store
  read-only. Maintenance requires an approved Slurm allocation, exclusive lock
  and no surviving managed processes. Use selective `gc-hpc` only; do not run
  unrestricted Nix GC or delete store paths manually.
- See `docs/bmrc-hpc.md` for live acceptance and remaining limitations. CI does
  not certify live cluster behaviour.

## Secrets

- Never commit passwords, tokens, keys, Bitwarden exports/sessions, `.env` secrets, or decrypted credentials. `.gitignore` is not a security boundary.
- Bitwarden Cloud and the official `bw` CLI are the secret authority for new application credentials. The owner explicitly requested migration of the existing encrypted Ansible Vault for legacy Wi-Fi, VPN, Tailscale, SSH and future NAS provisioning. Only its encrypted ciphertext may be committed; never decrypt it into the repository or Nix store. Commit references and consumer configuration only; retrieve secrets at runtime, never during Nix evaluation. The explicitly requested legacy Ansible Vault ciphertext in ansible/vault/secrets.vault is a narrow exception; never decrypt it into Git, never commit its password, and never pass its decrypted contents into Nix.
- Keep materialized credentials ephemeral and restrictive, preferably under `$XDG_RUNTIME_DIR`. CI must not require production vault access.

## Desktop And Hardware

- Ansible owns login/PAM/SDDM *verification* and machine-specific system changes; Home Manager and plasma-manager own user desktop configuration. Keep Plasma, Qt and compiled widgets on the Kubuntu pin; the only Nix plugin loaded into Kubuntu Plasma is the single sanctioned extension documented in the Desktop Runtime Boundary above.
- Prefer the shared Catppuccin theme configuration in `home/desktop/theme.nix`, with Mocha as the default and Latte, Frappé and Macchiato as selectable variants. Keep the Peach (`#fab387`) workspace highlight fixed across variants. Do not use a global theming framework that injects Nix-built KDE/Qt components into the Kubuntu-owned Plasma session.
- Confirm actual hardware before adding graphics, laptop, touchscreen, convertible, or Wayland workarounds. Never move a host-specific workaround into common configuration without evidence.
- Runtime behavior that requires a graphical session (session start, portals, extension loading, shortcuts in a live session) is verified on real Kubuntu hosts or VMs; generic CI never claims it. Mark unrun hardware tests unverified.

## Changes And Verification

- Prefer native Home Manager and plasma-manager options when they preserve runtime ownership and writable application state. Verify against pinned sources; retain raw assets and compatibility scripts where no equivalent exists.

- Make the smallest coherent change, preserve existing composition, and avoid speculative abstractions or broad package lists.
- Before editing, inspect relevant repository instructions and executable configuration. After editing, run the strongest applicable formatter, syntax check, lint, Nix evaluation/build, Ansible check, and runtime/idempotence verification available in the repository.
- Inspect the final diff and report checks that were not run. Do not silently change unrelated files or claim validation that was not executed.
