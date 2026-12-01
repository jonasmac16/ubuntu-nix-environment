# Ubuntu Nix Environment

Ubuntu **26.04 LTS / amd64** workstation configuration for `jonas`:

- `workstation-orcrb`: Intel-driven displays; NVIDIA RTX 5060 Ti for compute.
- `laptop-xps`: 2024 Dell XPS 13 9350 (Core Ultra 200V) with integrated graphics
  and the Intel IPU7 MIPI camera.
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
must be enabled for SDDM and, on `laptop-xps`, for `v4l2-relayd`. Start with an
existing `jonas` account with sudo access.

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

### laptop-xps camera and OEM kernel

`laptop-xps` is the 2024 Dell XPS 13 9350 (Core Ultra 200V, Lunar Lake). Its
Intel IPU7 MIPI camera and the OEM kernel it needs are managed by a second,
dedicated playbook play: only `laptop-xps` carries
`camera_profile: intel-ipu7` in the inventory, so `workstation-orcrb` and
`laptop-xps-2in1` never receive camera tasks, and `scripts/check-static`
asserts exactly that for every host.

The play installs the exact package set for the confirmed hardware — the
signed `linux-oem-26.04` kernel meta with its in-tree `ipu7`, `vision`,
`usbio` and `v4l2loopback` modules, Dell's `libcamhal-ipu7x` HAL with
`gstreamer1.0-icamera`, and `v4l2-relayd` — and nothing else. This is the
reproducible equivalent of the unscoped `ubuntu-drivers install` for this
machine, which is intentionally **not** used: an exact list stays convergent
across later applies, avoids unrelated driver changes, and cannot accidentally
select a DKMS flavour. IPU6 HALs, `libcamhal-ipu75xa`, third-party PPAs and
out-of-tree IPU/USBIO DKMS drivers are deliberately not used.

Before any package is touched, the play fails closed:

- **Hardware**: `product_name` must be `XPS 13 9350` and `lspci -nn` must show
  the Intel IPU7 controller `8086:645d` — the same PCI modalias Dell's
  `libcamhal-ipu7x` matches. The read-only discovery runs even under
  `--check`, so a dry run cannot skip the check.
- **TPM-FDE**: the root filesystem's device chain is traced with
  `findmnt`/`lsblk`. An unencrypted root and passphrase-only LUKS pass (a TPM
  merely being present in the machine is fine); a root unlocked through a
  systemd TPM2 enrollment fails with
  [LP #2175824](https://bugs.launchpad.net/canonical-kernel-snaps/+bug/2175824),
  because the OEM kernel/module debs do not fit the snap-managed TPM-FDE boot
  path, and an encrypted root whose enrollment cannot be inspected safely
  fails too.
- **Conflicting DKMS**: installed `intel-usbio-dkms`, `intel-ipu6-dkms`,
  `intel-ipu7-dkms`, `intel-vision-dkms` or `v4l2loopback-dkms` abort the
  apply. They are never purged automatically — remove them in a separate,
  explicit step and reboot before re-running. Unrelated DKMS modules are left
  untouched, but the newly installed OEM headers can trigger rebuilds for
  them, so review `dkms status` afterwards.

The signed Dell `resolute/somerville` apt source is managed as the static
file `/etc/apt/sources.list.d/dell-oem.sources` (`root:root`, mode `0644`),
signed with the `ubuntu-oem-keyring` keyring from Ubuntu's own archive; apt
metadata is refreshed on the apply that first creates the source. Afterwards
the transaction is audited before it runs: every package must have a resolute
candidate (never `(none)` or a stale Noble candidate), the kernel and module
metas must agree on one ABI, and `apt-get --simulate --no-install-recommends`
for the exact list must select no DKMS source (the signed OEM v4l2loopback
module satisfies `v4l2-relayd`'s virtual `v4l2loopback-dkms` dependency in
the same transaction), remove nothing — especially not the generic kernel —
and add no generic camera-module or compiler/build tool. A converged apply,
where nothing is left to install, simulates a no-op with no `Inst` lines and
passes the same audit. The install itself
runs with recommendations disabled, which skips unrelated OEM accessories
without losing the camera userspace, and with `policy_rc_d: 101` so nothing
starts the relay while the generic kernel is still booted; `depmod`,
initramfs and GRUB updates still run. `linux-firmware` arrives as the OEM
image's hard dependency rather than through a broad firmware package list.

**Reboot once after camera package changes.** `linux-image-generic` stays
installed and GRUB keeps it as the rollback entry. Boot normally and require
`uname -r` to end in `-oem`; if a saved or pinned GRUB choice boots the
generic kernel, select the OEM entry once through **Advanced options for
Ubuntu**. If the OEM boot misbehaves, select the generic entry from the same
menu and report the regression instead of removing either kernel. After the
reboot, re-run `./scripts/apply laptop-xps` and expect `changed=0`; the relay
comes up through the normal boot/generator path without a manual restart.

A first `--check` run executes the guards and shows the Dell source diff, but
the package-dependent tasks — candidate resolution, the transaction
simulation, the install and the relay enablement — skip: the simulated source
file and its indexes do not exist yet, so any candidate or simulation result
would be misleading. The normal apply and a second-run convergence check are
authoritative.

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

### Camera verification on laptop-xps

Device-node existence alone is not success; verify real capture after the
OEM migration:

- `uname -r` ends in `-oem`, and the generic kernel is still listed under
  **Advanced options for Ubuntu** as the rollback entry.
- The signed module packages are installed
  (`dpkg -l 'linux-modules-*-oem-26.04'`) and
  `modinfo -k "$(uname -r)"` resolves the `ipu7`, `vision`, `usbio` and
  `v4l2loopback` modules — not any DKMS build.
- `linux-firmware` is present with the IPU/vision firmware for this sensor,
  and `dmesg` shows the sensor binding and media graph rather than firmware
  errors.
- `systemctl status v4l2-relayd.service` shows the enabled group-lead unit,
  and the generated `v4l2-relayd@<instance>.service` instance for the camera
  is running through the normal boot/generator path, with no manual restart;
  `systemctl --user --failed` stays empty.
- A real application (Firefox, Cheese) shows live preview through the relay
  device and records a short video. Capture twice in one boot, and repeat
  after suspend/resume when the hardware is at hand.
- Re-run `./scripts/apply laptop-xps` after the reboot and require
  `changed=0`.

These hardware/login checks are separate from successful native builds and
widget smoke tests.
