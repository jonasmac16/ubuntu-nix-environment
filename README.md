# Kubuntu Nix Environment

Reproducible Kubuntu 26.04 LTS (amd64) workstations using Ansible for system provisioning and Nix/Home Manager for user configuration. Kubuntu retains ownership of Plasma, KWin and the system runtime. The separate headless BMRC HPC profile uses rootless Nix/Home Manager without Ansible or desktop components.

## Supported hosts

| Host | Hardware | Workspace profile |
| --- | --- | --- |
| `workstation-orcrb` | Intel display GPU, NVIDIA RTX 5060 Ti compute | research |
| `laptop-xps` | Dell XPS 13 9350, Intel IPU7 camera | research |
| `laptop-xps-2in1` | Dell XPS 13 7390 convertible | minimal |
| `bmrc-hpc` | BMRC x86_64 Linux cluster (logical host) | headless CLI |

## Unified storage (feature in development)

See the [storage setup guide](docs/storage.md) and [network shares runbook](docs/storage-network.md)
for the shared manifest, internal/portable drive enrollment, NFS, SMB3,
SSHFS, OneDrive migration and backup exclusions. Do not deploy the
incomplete feature branch. Nextcloud is deferred; HPC is excluded.

## BMRC HPC deployment

Follow the [BMRC runbook](docs/bmrc-hpc.md) for approved storage, bootstrap,
local settings and acceptance gates. Use `scripts/bootstrap-hpc`,
`scripts/apply-hpc`, `scripts/enter-hpc` and `scripts/tmux-hpc` rather than
the Kubuntu deployment commands below. Maintenance (`update-hpc`,
`rollback-hpc`, `gc-hpc`) requires an approved Slurm allocation and all
managed sessions closed. Nextflow and DataLad remain in site/shared Conda
environments. The HPC profile is not an Ansible inventory host.

## First deployment (Kubuntu)

Start with a working Kubuntu 26.04 desktop, an administrator account named `jonas`, the matching local hostname and a tested fallback login (second admin account and TTY). For the retired Nix-Plasma setup, complete the [migration runbook](docs/kubuntu-migration.md) first.

**Back up existing Bash startup files, GTK settings and KWin configuration before activation.** Managed files may be replaced without backups. Keep the Ansible Vault password available; see [vault usage](docs/vault.md).

```sh
git clone --branch kubuntu https://github.com/jonasmac16/ubuntu-nix-environment.git
cd ubuntu-nix-environment
./scripts/bootstrap
. /etc/profile.d/nix.sh
./scripts/check
./scripts/apply "$(hostname -s)" --check --diff
./scripts/apply "$(hostname -s)"
```

Run as `jonas`, not root. A full apply performs read-only preflight, an interactive conservative APT upgrade, reboot gates, Ansible provisioning, pinned Home Manager build and activation, then postflight. Review and confirm the APT transaction when prompted. Log out and back into **Plasma (Wayland)** after applying; reboot first whenever requested. See [deployment ordering](docs/architecture.md#full-deployment-order).

## Routine usage

| Command | Purpose |
| --- | --- |
| `./scripts/update` | Update system packages and deploy the latest committed flake |
| `./scripts/bootstrap` | Verify desktop prerequisites and install Nix if needed |
| `./scripts/check` | Lint, evaluate and build all host configurations without activation |
| `nix fmt` | Format all tracked Nix files |
| `nix fmt -- --ci` | Check repository-wide Nix formatting (fails on changes) |
| `./scripts/apply [host]` | Full local deployment, including the conservative interactive system upgrade |
| `./scripts/apply [host] --skip-system-upgrade` | Full provisioning without the general APT upgrade |
| `./scripts/apply [host] --check --diff` | Ansible simulation only; no package mutation or activation |
| `./scripts/apply [host] --home-only` | User configuration only; no APT or Ansible |
| `./scripts/check-kubuntu --preflight` | Read-only system checks |
| `./scripts/check-kubuntu` | Read-only post-activation checks |

The host argument is optional and defaults to the local short hostname. Home-only mode cannot be combined with Ansible options; it performs no system upgrade or Ansible work and warns if a reboot is pending. `--skip-system-upgrade` is a deliberate full-apply opt-out and cannot be combined with home-only or check mode. Repeat a full apply to check convergence; expect Ansible `changed=0` within its apt cache interval.

## Shell environment

Home Manager configures both Bash and Zsh while leaving the Zsh executable owned by Kubuntu. Zsh sources the Nix daemon profile and Home Manager session variables; Starship is enabled for both shells with the selected Catppuccin palette (Mocha by default). Zsh history, completion, autosuggestions and syntax highlighting are managed declaratively. Open a new login shell or log out and back in after applying.

## Desktop theme

Catppuccin is the shared desktop palette. The default is **Mocha** with Peach accents. Switch `desktop.theme.catppuccin.flavor` (defined in `home/desktop/theme.nix`) to `mocha`, `macchiato`, `frappe`, or `latte`, then run `./scripts/check` and apply the configuration. GTK, Papirus icons, cursors, Plasma colours, Konsole, Kate, Wofi, Panel Colorizer, KWin outlines and Alacritty consume the same selection. The active workspace indicator remains Peach (`#fab387`) in every flavour. Alacritty is installed by Ansible from Ubuntu apt; Home Manager manages only its configuration and theme data. Use a full apply for this migration. Alacritty uses 80% opacity and compositor blur; the top panel also uses 80% background opacity with blur.

| Shortcut | Action |
| --- | --- |
| Meta+D | KRunner application launcher |
| Meta+Return | Alacritty |
| Meta+E / B | Dolphin / browser |
| Alt+F2 | General KRunner |
| Meta+S | KRunner file search |
| Meta+Space | Toggle floating |
| Meta+Q / F | Close / maximize window |
| Meta+J / K | Next / previous window |
| Meta+Arrow | Directional focus |
| Meta+Ctrl+Arrow | Move tiled window |
| Meta+Shift+Arrow | Resize tiled window |
| Meta+Ctrl+Return | Make master |
| Meta+I / Meta+Ctrl+D | Increase / decrease master count |
| Meta+Alt+1 through 9 | Select tiling layout |
| Meta+Alt+L | Cycle layout |
| Meta+1 through 9, 0 (active desktops only) | Switch desktop; repeat to return to last-used desktop |
| Meta+Shift+1 through 9, 0 (active desktops only) | Move window and follow |
| Meta+Ctrl+1 through 9, 0 (active desktops only) | Move window without following |
| Meta+Tab / Meta+Shift+Tab | Next / previous desktop |
| Meta+Z | Toggle last-used desktop |
| Meta+G | Open the Bitwarden vault in Vicinae |
| Meta+Print / Meta+Shift+Print | Full / region screenshot |

Window focus follows the mouse immediately, without automatic raising. Keyboard navigation retains its existing behavior; automatic pointer centering is not implemented. Click-to-raise is unchanged. This applies to the three desktop hosts only. For rollback, restore the previous Home Manager generation and the prior effective `FocusPolicy`, `DelayFocusInterval` and `AutoRaise` values in `kwinrc` (removed keys may persist with `overrideConfig = false`), then log out and back in.

See [architecture](docs/architecture.md#desktop-and-workspaces) for workspace templates and configuration locations.


## Immediate paste from Klipper and Emojier

On the three desktop hosts, the Home Manager-managed `auto-paste.service`
uses the pinned, vendored
[kde-auto-paste source](https://github.com/vasi/kde-auto-paste/tree/0bab93dfe231b79fb53ad913020de76e00473112)
to paste Klipper selections and Emojier choices with the upstream Shift+Insert
RemoteDesktop-portal keyboard mechanism. The helper is Wayland-only, is tied to
the Plasma graphical session, and requests keyboard permission from the user.
The portal's restore token remains in the user's private cache, never in the
Nix store or repository.

The helper records the application that was focused when the picker opened.
It cancels rather than guessing if that exact window cannot regain focus within
a bounded wait. It does not paste ordinary clipboard changes and does not
change Klipper/Emojier shortcuts or ordinary manual copy/paste. Shift+Insert
compatibility still depends on the destination application.

Inspect the user service with:

```sh
systemctl --user status auto-paste.service
journalctl --user -u auto-paste.service -b
```

For immediate recovery, run
`systemctl --user disable --now auto-paste.service`. Remove the managed module
from Home Manager for a persistent configuration rollback. Revoke keyboard
permission through the desktop portal controls where available; deleting
`~/.cache/kde-auto-paste/restore_token` removes only the helper's cached restore
token and is not proof that the portal grant was revoked.

Vicinae is configured to close on Escape and focus loss. The latter requires
Wayland layer-shell keyboard interactivity `on_demand` rather than the
default `exclusive` mode. The Bitwarden extension retains explicit
Paste Password, Paste Username and Paste TOTP actions; Copy actions remain
available. No setting exists in the pinned extension to make Paste the default
action.

**Credential-paste privacy remains unresolved.** The pinned native
`Clipboard.paste()` path creates a temporary ordinary clipboard offer and
later restores the previous clipboard; the current sensitive-copy patch does
not mark this paste offer as concealed. Do not treat this configuration as
certification that credentials cannot enter Klipper or other clipboard
history. The existing paste action is not routed through kde-auto-paste, and
no credential watcher or alternative injection path is added. Until that
privacy boundary is verified or corrected in the native application, use the
explicit paste action only with awareness of this limitation.

This feature has not been deployed or live-tested on the three workstations.


### Krohnkite minimum-size workaround

A global KWin Window Rule forces the minimum size of every normal window to
`1 × 1` pixels. Its window-class match is left Unimportant, matching the
Krohnkite recommendation while using a non-zero minimum so KWin never receives
a zero-sized minimum geometry. The rule is declarative in
`home/desktop/default.nix`; it does not change window classes, tiling layouts,
or the existing focus policy.

The equivalent manual setting is **System Settings → Window Management →
Window Rules**: add a rule with Window class **Unimportant**, Window types
**Normal Window**, then add **Minimum Size**, set its mode to **Force**, and
set the dimensions to **1 × 1**. The Home Manager rule manages this globally,
so do not add a duplicate manual rule.

## Updates and rollback

For routine host updates, run `./scripts/update` as `jonas` from a clean `kubuntu` checkout. It verifies the branch is fast-forwardable, updates it from origin, then delegates once to `scripts/apply`. The full apply performs the conservative APT refresh, simulation and interactive upgrade using `apt-get --no-remove upgrade --with-new-pkgs`, followed by Ansible and the pinned Home Manager activation. The wrapper never performs a second package transaction. Held-back packages are left alone; reboot-required stops the deployment with status 75. It does not merge pending dependency PRs.

Normal deployments preserve `flake.lock`. Review the [automated dependency update workflow](docs/flake-updates.md), or explicitly update and validate:

```sh
nix --extra-experimental-features 'nix-command flakes' flake update
./scripts/check
git diff -- flake.lock
./scripts/apply "$(hostname -s)"
```

Ubuntu package updates and Nix dependency pin changes remain separate transactions, even when orchestrated by the update script. A later failure does not roll back the Git fast-forward or APT changes. Home Manager generation rollback only restores user configuration; it cannot revert system packages, kernels, running services or repository state. Do not change `home.stateVersion` as part of routine updates.

For user configuration rollback, run `home-manager generations` and execute the desired generation's `activate` script, then re-run the Ansible baseline and log out/in. Keep the previous generation until the new session is verified. Home Manager rollback does not revert apt packages, kernels, SDDM, PAM or network configuration; see [rollback boundaries](docs/kubuntu-migration.md#6-rollback-boundaries).

## Troubleshooting and acceptance

- Nix missing from PATH: source `/etc/profile.d/nix.sh`; if the daemon is unreachable, inspect `systemctl status nix-daemon.socket nix-daemon.service`.
- Ansible become prompt timeout: verify `/usr/bin/sudo.ws` exists; rerun bootstrap if needed.
- Rounded Corners package mismatch: inspect the installed KWin and effect versions, update through the conservative full apply, reboot when requested, and retry. Never force-remove the effect or force KWin package changes.
- If `scripts/apply` exits 75, reboot Kubuntu and rerun the same command from the same checkout. Git and completed APT transactions remain applied; the next run resumes through preflight and the normal sequence.
- After login, run `./scripts/check-kubuntu` and inspect `journalctl --user -b` for extension or startup failures. Test shortcuts, tiling, application launches, lock/unlock and the panel.
- For camera, power, scaling and native extension verification, follow the [architecture and acceptance notes](docs/architecture.md) and [migration runbook](docs/kubuntu-migration.md).

Passing CI does not certify a live Plasma session or physical hardware.

## Documentation

| Document | Scope |
| --- | --- |
| [BMRC HPC deployment](docs/bmrc-hpc.md) | Rootless runtime, maintenance and live acceptance |
| [Architecture and workings](docs/architecture.md) | Design, modules, runtime integration, hardware and detailed operational notes |
| [Migration runbook](docs/kubuntu-migration.md) | Clean installation, legacy migration and rollback |
| [Application modules](docs/application-modules.md) | Applications and host selection |
| [Bitwarden, Vicinae and SSH agent](docs/bitwarden-vicinae.md) | Password quick access, SSH-agent setup, clipboard boundaries and recovery |
| [Dependency updates](docs/flake-updates.md) | CI, lock updates and caching |
| [Validation](docs/validation.md) | Evidence, upstream references and test boundaries |
| [Vault usage](docs/vault.md) / [migration](docs/vault-migration.md) | Secret provisioning |
| [Repository instructions](AGENTS.md) | Maintenance constraints |

The flake checks also evaluate each host with all four Catppuccin flavours. These matrix checks evaluate activation derivations without building alternate generations; the normal host checks still build the selected configurations.

The historical terminal tooling is restored under `home/terminal/`, with Bash and Zsh integrations and shared Catppuccin colours. The `rsync-mirror` alias retains its historical `--delete` behavior; review destinations before use.

All three desktop hosts install Home Manager tmux with the pinned Catppuccin
plugin and shared theme flavour. BMRC retains native tmux with palette-based
colours and the dedicated `tmux-hpc` wrapper. All four managed configurations
use Ctrl+A (twice to send a literal Ctrl+A), prefix then `|` or `-` for
splits, Alt-arrow for pane navigation, prefix then `r` to reload, mouse mode
and a 10,000-line history. Catppuccin v2.1.3 retains existing theme colour
options on reload; after changing flavour, start a fresh desktop tmux server
once existing sessions have finished. BMRC's managed shell aliases and native reload
procedure are documented in [the HPC runbook](docs/bmrc-hpc.md).


For the detailed Catppuccin palette, audited application coverage, Stylus import and remaining desktop/SDDM verification, see docs/catppuccin-theming.md.
