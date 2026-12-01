# Ubuntu Nix Environment

Ubuntu **26.04 LTS / amd64** workstation configuration for `jonas`:

- `workstation-orcrb`: Intel-driven displays; NVIDIA RTX 5060 Ti for compute.
- `laptop-xps`: XPS laptop with integrated graphics.
- `laptop-xps-2in1`: Dell XPS 13 7390 2-in-1 with integrated graphics.

## Desktop

**Ubuntu SDDM → Nix Plasma Wayland → KWin with Kröhnkite.** Home Manager and
plasma-manager configure the desktop. Plasma, Qt, and compiled widgets share
one Nixpkgs pin; do not install these plugins into an Ubuntu-provided Plasma.

### KDE/Plasma migration

This configuration replaces the original `greetd` + Cage + `gtkgreet` login
stack and the Sway/Foot desktop with SDDM and a Nix-managed KDE Plasma Wayland
session. Ansible publishes the **Plasma (Nix Wayland)** SDDM entry, selects SDDM
for the next graphical boot, and removes this repository's obsolete Sway session
entry. Home Manager supplies Plasma, KWin, KDE applications, portals, widgets,
and the user session environment.

On an existing installation, run `./scripts/apply <host>`, reboot, then select
**Plasma (Nix Wayland)** in SDDM. The migration does not remove unrelated
system display-manager packages or a separately installed desktop environment.

The floating top panel contains Kickoff, Kara, Window Title Fork, flexible
spacing, PlasMusic Toolbar, system tray and clock. Panel Colorizer supplies
Dracula panel colors. Plasma uses the official Dracula color scheme with
Breeze components; Kate and Konsole also use Dracula. Wofi uses matching CSS.

The default wallpaper is [347106.jpg from GetWallpapers](https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg),
a hash-verified 3840×2160 JPEG downloaded during the build. No login-time download
is needed. The repository references the image rather than redistributing it.

| Shortcut | Action |
| --- | --- |
| Meta+Space | Wofi application launcher (`drun`) |
| Meta+Shift+Return | Konsole |
| Alt+F2 | KRunner |
| Meta+Return | Kröhnkite: make master |
| Meta+Alt+H / L | Kröhnkite: focus left / right |
| Meta+J / K | Kröhnkite: focus down / up |
| Meta+Alt+T / M | Kröhnkite: tile / monocle layout |
| Meta+Alt+D | Kröhnkite: decrease |
| Meta+Alt+R / Meta+Alt+Shift+R | Kröhnkite: rotate / rotate part |

Wofi uses its documented normal-window mode, a KWin placement rule, and a
Kröhnkite floating exception. Both Ubuntu and Nix desktop entries are visible.

Firefox comes from Nixpkgs and is updated only through `flake.lock`; application
self-updates are disabled by policy. The official signed [Zotero Connector](https://www.zotero.org/download/)
is pinned by version and hash in `home/research.nix` and installed through
Firefox's `ExtensionSettings` policy, so bump the version and hash together when
updating it. Zotero itself is installed from Nixpkgs and keeps its profile,
database, attachments and sync credentials under the user's home.

Zotero 10.0.4 bundles Firefox ESR 140.17.0esr, which reached end of life on
2026-10-13. `flake.nix` carries a single exact `permittedInsecurePackages`
exception for that runtime; remove it once Zotero's package uses a supported ESR.

## Install and apply

Run locally as `jonas` on the selected host. Ubuntu's **Universe** repository
must be enabled for SDDM. Start with an existing `jonas` account with sudo access.

```sh
./scripts/bootstrap
# Bootstrap cannot modify the calling shell; load Nix into it now:
. /etc/profile.d/nix.sh
./scripts/check
./scripts/apply laptop-xps
```

Scripts work from any directory. Bootstrap installs Ubuntu prerequisites and,
when the canonical multi-user artifacts are missing, the official standalone
multi-user Nix installation. `https://nixos.org/nix/install` currently answers
with a 302 redirect and an empty body — the failure that let the old
`curl | sh` line report success without installing anything — so bootstrap
downloads with `--location`, refuses to run an empty download, and executes
the installer with `--daemon --yes`. It verifies the default-profile `nix` by
absolute path and requires daemon connectivity first; only afterwards does it
create the `/etc/profile.d/nix.sh` login hook (`root:root`, mode `0644`) when
absent, never overwriting an existing hook. Apply builds the pinned
Home Manager generation, activates it, then runs pinned Ansible locally with
sudo password prompting. It checks the username, host and Ubuntu release.

Apply forcibly replaces the existing Bash startup files: Home Manager
overwrites `~/.bashrc`, `~/.profile`, and `~/.bash_profile` without creating
backup copies. Any differing existing contents in those files are permanently
lost and are not recoverable through Home Manager, so copy wanted changes out
of them before the first apply. A real directory at one of those paths is not
recursively deleted — activation fails and the directory must be resolved
manually.

### Nix bootstrap troubleshooting

After bootstrap, Nix problems fall into distinct categories with separate
recoveries:

- `nix: command not found` in an already-running shell: Nix is installed and
  verified, but bootstrap's child process cannot modify its parent. Run
  `. /etc/profile.d/nix.sh`, or start a new login shell; Ubuntu Bash login
  shells source the hook automatically.
- Download failure: bootstrap exits nonzero with `Downloading the Nix
  installer failed.`, or reports that the downloaded installer is empty and
  refuses to execute it. Nothing ran and nothing was installed. Check the
  network or TLS path, then rerun `./scripts/bootstrap`.
- Incomplete installation: bootstrap exits nonzero naming the missing
  `/nix/var/nix/profiles/default/bin/nix` or
  `/nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh`, without
  printing success or installing a login hook. A `nix` found elsewhere on
  `PATH` is warned about and does not count as the required installation.
  Inspect the installer output above the diagnostic and rerun.
- Invalid existing login hook: an existing `/etc/profile.d/nix.sh` that does
  not source the daemon profile is never overwritten; bootstrap exits nonzero
  naming the file. Correct or remove it manually, then rerun.
- Daemon connectivity failure: bootstrap reports distinctly that Nix is
  installed but its daemon is unreachable. Check
  `systemctl status nix-daemon.socket nix-daemon.service` and rerun once the
  daemon answers.

### Ansible become / sudo-rs

Ubuntu 26.04 selects `sudo-rs` through `update-alternatives` as the system
`sudo`, but the pinned Ansible Core 2.21.4 does not reliably recognize its
password prompt. Classic sudo lets Ansible's `-p` option replace the whole
prompt, whereas `sudo-rs` nests that text inside its own `[sudo: …]` prefix
and lets PAM print a separate `Password:`. Ansible never sees the prompt it
waits for, so `scripts/apply` fails with `Timed out waiting for become
success or become password prompt`. That is a prompt-detection
incompatibility, not an SSH or network reachability failure, and the local
connection itself is unaffected.

The inventory sets `ansible_become_exe: /usr/bin/sudo.ws`, directing only
Ansible's privilege escalation to classic sudo; normal interactive `sudo`
keeps using the system-selected implementation, and Ubuntu's alternatives
selection is not changed. Standard Ubuntu 26.04 installations already
contain the binary. On a nonstandard or minimized system where it is
missing, run `sudo apt-get update && sudo apt-get install --yes sudo`, or
rerun `./scripts/bootstrap`, before retrying apply. Raising the timeout does
not repair an unrecognized prompt.

**Reboot after the initial apply**, then select **Plasma (Nix Wayland)** in SDDM.
The playbook configures the next graphical boot without stopping your current
display manager. Later Plasma/widget updates also require logout/login.

Ansible owns SDDM, PAM, NetworkManager, Netplan's renderer selection, PipeWire
system packages, power/storage services, and `/run/opengl-driver` persistence.
Home Manager owns the complete desktop environment, user units, D-Bus services,
portals and applications. Its first activation may warn that GPU setup is
needed; the following Ansible step installs the matching Mesa link and tmpfiles
configuration.

Netplan's global renderer is repository-managed through
`/etc/netplan/50-network-manager.yaml` (`root:root`, mode `0600`): the playbook
selects `renderer: NetworkManager` and a handler runs `netplan apply` after
NetworkManager starts, and only when that file changes. Existing interface
definitions and NetworkManager-generated `/etc/netplan/90-NM-*.yaml` profiles
remain untouched. `netplan apply` can briefly interrupt live network links, so
apply when a short disconnection is acceptable. A device explicitly pinned to
`renderer: networkd` overrides this global default and would require separate
migration rather than being silently rewritten.

The Ubuntu SDDM greeter uses its distro default display backend/theme, independent
of the Nix user's Wayland session. That greeter runs on Ubuntu's default X11
backend, so the playbook installs `xserver-xorg` to provide `/usr/bin/X`;
`xwayland` alone only runs X clients inside a Wayland session and cannot start
the greeter. The selected user session remains **Plasma (Nix Wayland)**. Its
desktop entry intentionally omits `TryExec` because SDDM evaluates that key as
the unprivileged pre-login `sddm` user, which cannot access the launcher beneath
`jonas`'s private home and would therefore hide the session before
authentication. Home-directory permissions stay unchanged: the playbook's
preflight assertion checks the launcher, and the authenticated `jonas` executes
`Exec`. Screen-lock authentication uses a flat `kde` PAM service whose short
`pam_unix.so` module names make Nix libpam load the matching Nix
`pam_unix.so` from its own module directory. Nix's module performs the
privileged shadow check through `/run/wrappers/bin/unix_chkpwd`, which the
playbook links to Ubuntu's root:shadow setgid helper (`/usr/sbin/unix_chkpwd`,
mode `2755`) both immediately and through a `systemd-tmpfiles` configuration
that recreates the link on the volatile `/run` filesystem after reboot. The
two-line service avoids distro/Nix include-chain and module dependencies, and
no global PAM service is changed. Fingerprint login and KWallet PAM
auto-unlock are not configured.

Plasma 6.8.0 also has an independent prompt-timing bug: submitting a password
before the lock screen's PAM worker is ready, or during the failure delay
after a rejected attempt, can drop the response so nothing happens. Wait for
a fresh prompt and submit the password once; this UI race ([KDE bug
515299](https://bugs.kde.org/show_bug.cgi?id=515299)) is not evidence that
the helper fix failed.

### NVIDIA compute and host-specific features

Plasma uses Intel/Mesa on all three hosts. Before selecting an NVIDIA compute
driver on the workstation, inspect `lspci -nnk`, `ubuntu-drivers list --gpgpu`
(from Ubuntu's `ubuntu-drivers-common` package), and `nvidia-smi` if a driver is
already installed. The repository does **not** guess the driver branch or add a
CUDA toolkit without an identified compute workload. Ubuntu owns the kernel
driver; Nix compute libraries may require explicit version-compatible integration.
Touchscreen rotation, tablet switches, display names and GPU device paths also
require target discovery before adding host-specific settings.

## Updates and rollback

Normal apply/check operations enforce the existing lockfile. To explicitly
update all Nix sources:

```sh
nix --extra-experimental-features 'nix-command flakes' flake update
./scripts/check
git diff -- flake.lock
./scripts/apply laptop-xps
```

`home.stateVersion = "25.11"` remains unchanged: it controls migrations, not
package freshness. Ubuntu security/package upgrades and Nix installer upgrades
are separate system-maintenance operations; apply ensures required apt packages
exist rather than silently performing a full OS upgrade.

For a user configuration rollback, run `home-manager generations` and execute
the desired generation's `activate` script. Then rerun the Ansible playbook
against that host to synchronize the system's Mesa link, and log out/in. Keep
the old generation until the new session has been verified. A Home Manager
rollback does not revert apt packages, PAM or display-manager changes.

## Validation (no VM or container)

```sh
./scripts/check
```

This runs shell syntax checks, ShellCheck, shfmt, nixfmt, YAML lint, Ansible syntax
and lint, per-host inventory checks, deployment orchestration tests, and
`nix flake check`. Flake checks build all three Home Manager profiles and verify
desktop executables, widget metadata/configuration XML, native plugin linkage,
user units, D-Bus files, desktop entries and wallpaper decoding. A sandboxed
generated-configuration test also checks KConfig writer idempotence, the graphical
login environment, and correct Bash execution/retry of plasma-manager scripts. A
separate sandboxed
Xvfb + private D-Bus test loads every requested widget using `plasmoidviewer`
and starts Wofi in normal-window mode. It never activates the real home profile.

CI runs the same checks. Generic CI and the development host never execute
the real Ubuntu 26.04 installer path, so bootstrap's download, installation
and daemon verification are runtime steps that must be exercised on the
target Ubuntu host itself. See [validation notes](docs/validation.md) for
resolved versions, upstream references, observed failures and the boundary
of testing.

### Checks on the actual Ubuntu host

After initial installation, inspect the system-only dry run:

```sh
nix --extra-experimental-features 'nix-command flakes' develop --no-update-lock-file . --command \
  ansible-playbook -i ansible/inventory/hosts.yml ansible/site.yml \
  --limit laptop-xps --ask-become-pass --check --diff
```

Run the same playbook normally twice to verify Ansible convergence (`changed=0`
on the second run, within the apt cache interval). Use the playbook directly for
dry runs: `scripts/apply ... --check` still activates Home Manager first.

For Netplan, first inspect each host's merged configuration (`sudo netplan get
all`) for device-level `networkd` renderer overrides; these take precedence
over the global default and require separate migration. The dry run above
reports the new renderer file without applying networking, because check mode
skips the `netplan apply` handler. After the real apply, verify that
`/etc/netplan/50-network-manager.yaml` is owned by `root:root` with mode
`0600`, that `sudo netplan get network.renderer` returns `NetworkManager`, and
that `sudo netplan status --all` and `nmcli device status` show NetworkManager
managing the relevant devices with normal connectivity.

After reboot, verify:

- `/usr/bin/X` is executable (`dpkg-query -W xserver-xorg xserver-xorg-core`
  succeeds) and the SDDM greeter starts without
  `Failed to start display server process`.
- The greeter lists a visible, selectable **Plasma (Nix Wayland)** entry; select
  it once so any previously empty remembered-session state is replaced.
- SDDM login and Plasma lock/unlock using the local password.
- `echo "$XDG_SESSION_TYPE"` is `wayland`; `systemctl --user --failed` is empty.
- Wofi opens, floats and launches both Ubuntu and Nix applications.
- Kröhnkite tiles windows, and all four requested widgets render correctly.
- Wallpaper on all outputs, panel layout, and panel reapplication without duplicates.
- Audio, network changes, suspend/resume and external monitors.
- KDE file dialogs and screen sharing with a real application.
- `nvidia-smi` and the intended compute workload on the workstation.

These hardware/login checks are separate from successful native builds and
widget smoke tests.
