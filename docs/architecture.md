# Architecture and workings

> Release-specific package versions and OEM details below are historical LTS evidence unless explicitly identified as current. The active target is `kubuntu-settings.yml`; see the validation record before deployment.

This document explains the design behind the deployment commands in the [README](../README.md). Executable manifests and [repository instructions](../AGENTS.md) are authoritative.

## System design

Kubuntu owns the OS, kernel, firmware, drivers, SDDM, PAM, system services, Plasma, KWin, Qt, KDE Frameworks, portals and KDE-integrated applications. Ansible verifies the baseline and provisions explicitly scoped system extras. Nix/Home Manager owns independent applications, shell, fonts, user data and declarative preferences through plasma-manager. Panel Colorizer is the sole approved Nix-native Plasma plugin exception.

```mermaid
flowchart TD
    A[Kubuntu desktop and system runtime] --> B[Ansible baseline and host extras]
    C[flake.nix and flake.lock] --> D[Home Manager host configuration]
    D --> E[Common modules and host overrides]
    E --> F[User applications and XDG assets]
    E --> G[plasma-manager configuration]
    B --> H[Distro Plasma Wayland session]
    F --> H
    G --> H
```

## Repository composition

| Location | Responsibility |
| --- | --- |
| `flake.nix`, `flake.lock` | Pinned inputs, host configurations, development shell and build checks |
| `home/common.nix` | Shared user configuration and module imports |
| `home/hosts/` | Host-specific application selection, workspace profile and hardware preferences |
| `home/desktop/` | Themes, panels, shortcuts, workspace rules and KWin scripts |
| `home/applications/` | Independent applications and research tooling |
| `ansible/site.yml`, `ansible/tasks/` | Local system provisioning and guarded hardware tasks |
| `ansible/inventory/`, `ansible/group_vars/` | Host capabilities and shared variables |
| `scripts/` | Bootstrap, apply, validation and cache publishing |
| `.github/workflows/` | Native checks and weekly dependency integration |

Secrets are retrieved at runtime, never during Nix evaluation. Bitwarden is the authority for new application credentials; legacy encrypted Ansible Vault data is retained for provisioning. See [vault usage](vault.md) and [migration](vault-migration.md). Never commit decrypted credentials.

### Extending Home Manager

Firefox policies, customization and assets are grouped under `home/applications/firefox/`. Common applications are explicitly imported through `home/applications/default.nix`. The two research hosts share `home/profiles/research.nix`, and both laptops share `home/profiles/laptop.nix`; host modules retain hardware-specific settings. Desktop appearance, panels, extensions, startup compatibility and tools are separated under `home/desktop/`, with `home/desktop/default.nix` composing them alongside window-management modules. Add new applications as focused modules and import them from the appropriate bundle. Prefer native Home Manager and plasma-manager options; preserve writable application state and the distro runtime boundary. Recursive formatting checks cover all Nix files under `home/`.

## Desktop and workspaces

**Kubuntu SDDM → distro Plasma (Wayland) → KWin with Kröhnkite.** Kubuntu
owns the complete desktop runtime: Plasma, KWin, KDE Frameworks, Qt, KIO,
portals, SDDM, PAM and the KDE applications (Konsole, Kate, Dolphin,
Spectacle, System Settings). Except for Panel Colorizer, no Nix-built native plugin is loaded into distro Plasma
processes — there is no custom session entry, no Nix-supplied portal and no
Nix PAM integration.

Home Manager and plasma-manager own the user side: independent applications
(Firefox, Zotero, Wofi, developer tools), declarative desktop settings
(panels, window rules, global shortcuts, virtual desktops, themes,
Konsole/Kate preferences) and **data-only** extension assets under
`~/.local/share`, discovered by the distro shell through standard XDG
paths.

The non-floating top panel contains PlasMusic Toolbar, Window Title Fork, flexible
spacing, Nokara, system tray and clock. Panel Colorizer uses the selected
Catppuccin Base/foreground; Plasma uses a generated Catppuccin Peach KColorScheme
with distro Breeze components. GTK uses Catppuccin GTK, Papirus icons and
Catppuccin cursors. Konsole, Kate syntax highlighting, Wofi and Alacritty
share the same flavour palette. The active Nokara workspace pill remains
Peach (`#fab387`) with a dark foreground across all four variants.

`desktop.theme.catppuccin.flavor` selects `mocha` (default), `macchiato`,
`frappe` or `latte`. `home/desktop/catppuccin-palette.nix` is the canonical
palette mapping for generated desktop assets. Alacritty is set to 90% opacity
with compositor blur; the panel remains opaque.

> **Extension ownership:** Kröhnkite, Window Title, PlasMusic Toolbar and
> **Nokara** are pure data and ship as pinned user assets under
> `~/.local/share`. Nokara (`com.n3thshan.nokara`, upstream revision
> `bf0d003b856bfdb8b43d6767488e794bfbb03c2d`) is a QML/JavaScript-only
> virtual-desktop applet that replaced Kara in the same left-side panel
> position; it needs no profile package and no QML import path.
> **Panel Colorizer contains a native Qt plugin and has no Kubuntu
> package**, so — by an explicit repository-owner decision — it is
> installed and managed from Nix instead: plasma-manager installs its
> pinned package, and a Home Manager-managed
> `~/.config/plasma-workspace/env/nix-native-extensions.sh` script adds
> the profile's QML import path for the Plasma session. It is the **only**
> Nix-built plugin distro Plasma ever loads. It is compiled against the
> pinned Nix Qt/KF6/Plasma, so loading on the distro Plasma 6.6 / Qt 6.10
> shell is a mandatory live gate; see the
> [compatibility matrix](kubuntu-migration.md#3-extension-compatibility-matrix).

The default wallpaper is [347106.jpg from GetWallpapers](https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg),
a hash-verified 3840×2160 JPEG downloaded during the build. No login-time download
is needed. The repository references the image rather than redistributing it.

Move-and-follow uses the repository-managed KWin script in `home/desktop/kwin/move-follow.nix`, installed by Home Manager. Numeric bindings follow the selected workspace profile; unused bindings are explicitly cleared. See `home/desktop/kwin/keybindings.nix` for all bindings.

### Workspace assignment templates

| Host | Profile | Ordered desktops |
| --- | --- | --- |
| `workstation-orcrb` | `research` | Web, Literature, Writing, Code, Compute, Data, Figures, Comms, Media, System |
| `laptop-xps` | `research` | Web, Literature, Writing, Code, Compute, Data, Figures, Comms, Media, System |
| `laptop-xps-2in1` | `minimal` | Web, Work, Code, Other |

Select a different template with `desktop.workspaces.profile` in the host module.
The ordered definitions in `home/desktop/kwin/workspace-profiles.nix` drive desktop
names, stable IDs (`Desktop_1` etc.) and numeric shortcuts. The class registry
in `home/desktop/kwin/workspace-applications.nix` contains candidate application
identifiers, not a package list. Native KWin rules apply only to normal windows
at creation; manual moves remain possible and Kröhnkite controls tiling.
`desktop.workspaces.assignApplications = false;` disables generated assignments
without changing desktop names or shortcuts. Wofi remains independent.

Note that new Konsole windows (including Meta+Return) are assigned to the
Compute/Development/Code workspace. After applying, log out and back in:
existing desktop IDs may be replaced by the deterministic IDs and session
restore or manually configured rules referencing old IDs may need adjustment.
Back up local KWin configuration before the first migration. Check the actual
window class with `/usr/bin/qdbus6 org.kde.KWin /KWin queryWindowInfo` or
KWin's Detect Window Properties UI, and update the registry if necessary.

Wofi uses its documented normal-window mode, a KWin placement rule (verified
against the KWin 6.6 `PlacementPolicy` enum: centered = 5) and a Kröhnkite
floating exception. Both distro and Nix application entries are visible to
it.

Firefox comes from Nixpkgs and is updated only through `flake.lock`; application
self-updates are disabled by policy. The official signed [Zotero Connector](https://www.zotero.org/download/)
is pinned by version and hash in `home/applications/firefox/default.nix` and installed through
Firefox's `ExtensionSettings` policy, so bump the version and hash together when
updating it. Zotero itself is installed from Nixpkgs and keeps its profile,
database, attachments and sync credentials under the user's home.

Zotero 10.0.4 bundles Firefox ESR 140.17.0esr, which reached end of life on
2026-10-13. `flake.nix` carries a single exact `permittedInsecurePackages`
exception for that runtime; remove it once Zotero's package uses a supported ESR.

### Optional Rounded Corners effect

Ansible may skip the native effect when its package is unpublished. The login script checks the installed distro package before contacting KWin, waits up to 15 seconds for the effects D-Bus interface, and reports an installed effect that fails to load. Missing optional packages do not fail startup. The desired KConfig settings remain declarative. `scripts/test-plasma-startup.py` exercises absence, readiness timeout, already-loaded, successful load and failed load with command stubs; live ABI compatibility remains a host acceptance check.

## Deployment internals

Scripts work from any directory. Bootstrap verifies the distro Plasma
session is present, installs Ubuntu prerequisites and, when the canonical
multi-user artifacts are missing, the official standalone multi-user Nix
installation. `https://nixos.org/nix/install` currently answers
with a 302 redirect and an empty body — the failure that let the old
`curl | sh` line report success without installing anything — so bootstrap
downloads with `--location`, refuses to run an empty download, and executes
the installer with `--daemon --yes`. It verifies the default-profile `nix` by
absolute path and requires daemon connectivity first; only afterwards does it
create the `/etc/profile.d/nix.sh` login hook (`root:root`, mode `0644`) when
absent, never overwriting an existing hook.

Apply order, each stage aborting the whole run on failure:

1. **Preflight** — read-only Kubuntu baseline checks
   (`scripts/check-kubuntu --preflight`).
2. **Ansible** — verifies the distro-owned Kubuntu stack (packages, session
   entry points, display-manager selection, distro PAM, base services) and
   the completed migration; applies only the minimal host extras
   (the 2-in-1's `iio-sensor-proxy`, and the separately scoped `laptop-xps`
   camera play).
3. **Home Manager** — builds and activates the pinned generation for the
   host (`--no-update-lock-file`).
4. **Postflight** — read-only checks against the activated profile.

`./scripts/apply <host> --check --diff` runs the Ansible playbook simulation
only; Home Manager is never built or activated with `--check`.

For user-space changes only, after a successful full apply, run
`./scripts/apply --home-only` (or `./scripts/apply laptop-xps --home-only`).
This skips Ansible and its password prompts, retains preflight/postflight,
and builds and activates the pinned Home Manager generation. Do not use it
when system prerequisites or Ansible configuration have changed. It cannot
be combined with Ansible options, including `--check`.

The full apply checks the installed KWin release against the installed and
candidate Rounded Corners PPA package build targets before installing the
effect. A mismatch or unrecognised package version stops provisioning.
Use normal Kubuntu system updates to synchronise the packages, reboot, then
rerun the full apply. Home-only mode skips this Ansible guard. A first-run
check-mode simulation with a newly configured PPA defers the guard until
real APT indexes are available.

Apply forcibly replaces the existing Bash startup files: Home Manager
overwrites `~/.bashrc`, `~/.profile`, and `~/.bash_profile` without creating
backup copies. Any differing existing contents in those files are permanently
lost and are not recoverable through Home Manager, so copy wanted changes out
of them before the first apply. A real directory at one of those paths is not
recursively deleted — activation fails and the directory must be resolved
manually.

### Session notes

Kubuntu's SDDM ships `/etc/sddm/wayland-session`, which sources `/etc/profile`
and then the user's `~/.bash_profile` (verified against the Resolute `sddm`
packaging); Home Manager's generated `~/.bash_profile` chains to
`~/.profile`, which sources `hm-session-vars.sh`. The Nix profile's data
directories therefore reach the distro session for independent Nix
applications and the one Nix-managed native extension applet. That
extension's compiled QML module resolves through Plasma's own
`~/.config/plasma-workspace/env/nix-native-extensions.sh` (sourced by
`startplasma`); the global session variables stay free of Qt, QML and portal
paths, which the postflight checker enforces. The data-only applets (Nokara,
Window Title, PlasMusic Toolbar) are plain user data and need no session
environment at all. plasma-manager's generated startup scripts run through
the pinned-Bash autostart runner and call Kubuntu's packaged tools
(`plasma-apply-*`, `qdbus6` through a user-local wrapper,
`/usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons`). The generated file
chain can be inspected with the optional snapshot diagnostics; the live login behavior is part of the
runbook's on-host checklist.

### Nix bootstrap troubleshooting

After bootstrap, Nix problems fall into distinct categories with separate
recoveries:

- `nix: command not found` in an already-running shell: Nix is installed and
  verified, but bootstrap's child process cannot modify its parent. Run
  `. /etc/profile.d/nix.sh`, or start a new login shell.
- Download failure: bootstrap exits nonzero with `Downloading the Nix
  installer failed.`, or reports that the downloaded installer is empty and
  refuses to execute it. Nothing ran and nothing was installed. Check the
  network or TLS path, then rerun `./scripts/bootstrap`.
- Incomplete installation: bootstrap exits nonzero naming the missing
  `/nix/var/nix/profiles/default/bin/nix` or
  `/nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh`, without
  printing success or installing a login hook. A `nix` found elsewhere on
  `PATH` is warned about and does not count as the required installation.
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

**Log out and back in after each apply** so panel, shortcut and theme
changes take effect in the distro Plasma (Wayland) session.

## Hardware provisioning

### NVIDIA compute and host-specific features

Plasma uses Intel/Mesa on all three hosts. Before selecting an NVIDIA compute
driver on the workstation, inspect `lspci -nnk`, `ubuntu-drivers list --gpgpu`
(from Ubuntu's `ubuntu-drivers-common` package), and `nvidia-smi` if a driver is
already installed. The repository does **not** guess the driver branch or add a
CUDA toolkit without an identified compute workload. Ubuntu owns the kernel
driver; Nix compute libraries may require explicit version-compatible integration.
Touchscreen rotation, tablet switches, display names and GPU device paths also
require target discovery before adding host-specific settings. The 2-in-1's
`iio-sensor-proxy` (screen rotation) is verified/installed by the baseline play,
scoped by the inventory's `sensor_profile`.

### Laptop battery power management

Both laptop inventory profiles enable TLP from the Ubuntu archive. Ansible
simulates the package transaction even in check mode and refuses any removal
except power-profiles-daemon or any upgrade of an existing package other than
TLP. If the distro desktop metapackage depends on power-profiles-daemon,
installation is blocked rather than removing that metapackage. TLP 1.8 does
not provide the Plasma power-profile selector; screen brightness, suspend
and battery reporting remain under the normal desktop components.

The repository configures automatic AC/battery switching, full CPU performance
and turbo on AC, and an 80% Intel P-state limit, disabled turbo, power-biased
EPP, Wi-Fi power saving and PCIe runtime power management on battery. USB
autosuspend is disabled to protect docks and peripherals. Firmware platform
profiles, suspend mode and charge thresholds are not forced. The workstation
is unaffected.

Run a full apply (or `./scripts/apply "$(hostname -s)" --check --diff` first).
Verify on each laptop with `sudo tlp-stat -s`, `sudo tlp-stat -p` and
`sudo tlp-stat -c` while plugged in and unplugged. The managed drop-in is
`/etc/tlp.d/99-workstation.conf`; explicit settings in an existing
`/etc/tlp.conf` take precedence and must be reconciled locally. No PPA or
automatic system upgrade is introduced.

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

`home.stateVersion = "26.11"` is an explicit, user-directed migration from
the previous `25.11` baseline (state versions control default changes of
stateful data, not package freshness). It was checked against the pinned
Home Manager: the value is in the supported enum, and the 26.11
state-version delta (Darwin Firefox `configPath`, notmuch defaults,
zellij KDL escaping, `programs.claude-code.configDir`) touches no option
this configuration uses — the Linux Firefox profile path is additionally
pinned explicitly in `home/applications/firefox/default.nix`. Ubuntu security/package upgrades
and Nix installer upgrades
are separate system-maintenance operations; the Ansible apply verifies
required distro packages exist rather than silently performing a full OS
upgrade.

For a user configuration rollback, run `home-manager generations` and execute
the desired generation's `activate` script, then re-run the Ansible baseline
play for that host and log out/in. Keep the old generation until the new
session has been verified. **A Home Manager rollback does not revert the
Kubuntu desktop, apt packages, PAM, SDDM, OEM camera packages or network
configuration**; distro-level rollback uses apt and the previous kernel, as
[documented in the runbook](kubuntu-migration.md#6-rollback-boundaries).

## Validation and CI

The `runtime-ownership` flake check inspects all three built Home Manager profiles for forbidden KDE desktop executables, session directories, D-Bus services, Plasma systemd units, unexpected plasmoids and QML modules, and global session environment overrides. Panel Colorizer remains the only allowed profile plasmoid and QML module. The static test suite exercises this policy with isolated profile fixtures and tests the Plasma startup runner's ordering, restart deduplication and failure propagation. This is independent of user preferences and complements the on-host postflight. Onboarding cleanup removes only symlinks at the three known Kubuntu desktop paths and respects Home Manager dry-run mode; regular user files at those paths are preserved.

The weekly flake-lock updater validates candidate inputs and applies Ansible in a disposable Kubuntu environment. Trusted workflows publish Home Manager runtime closures to Cachix with rolling per-host pins. See [dependency updates](flake-updates.md).

### Static and build checks

```sh
./scripts/check
```

This runs shell syntax checks, ShellCheck, shfmt, nixfmt, YAML lint, Ansible
syntax and lint, per-host inventory checks, the retired-task guard, the
camera-scoping assertions, deployment orchestration tests, and
`nix flake check`. Flake checks evaluate and build all three Home Manager
activation packages using the selected configuration, without asserting
particular workspace profiles, shortcuts, applications, widgets, wallpapers
or other desktop preferences. Nix module types and structural assertions
still apply. No real home profile is activated.

The older `scripts/check-home-config.py` and `scripts/check-assets.py` are
optional snapshot diagnostics for the configuration they were written for;
they are not part of the normal check or CI workflow and may need updating
before manual use. System ownership and deployment guards remain in place.

CI runs the same checks. Generic native CI never executes
the real Kubuntu installer or a live KDE desktop, so bootstrap's download,
the distro-stack verification, the session environment and every graphical
extension are runtime steps that must be exercised on the target Kubuntu
host or VM. See [validation notes](validation.md) for resolved
versions, upstream references, observed failures and the boundary of
testing, and [the migration runbook](kubuntu-migration.md) for the
clean-install and conversion procedures.

### Checks on the actual Kubuntu host

After installation, inspect the system-only dry run:

```sh
nix --extra-experimental-features 'nix-command flakes' develop --no-update-lock-file . --command \
  ansible-playbook -i ansible/inventory/hosts.yml ansible/site.yml \
  --limit laptop-xps --ask-become-pass --check --diff
```

or, equivalently, the apply-level simulation:

```sh
./scripts/apply laptop-xps --check --diff
```

Run the normal apply twice to verify convergence (`changed=0` on the second
run, within the apt cache interval). The read-only runtime checker covers
the rest:

```sh
./scripts/check-kubuntu            # full mode; run inside a graphical login
./scripts/check-kubuntu --preflight
```

It verifies distro package presence and provenance, the session entry
points, the display-manager markers, the enabled base services, the absence
of legacy artifacts, the absence of any KDE runtime in the Nix profile, and
extension discovery through `kpackagetool6`. Its session-provenance checks
report as warnings when no graphical session is active.

After a real login, verify (the runbook's checklist has the full list):

- SDDM offers the distro **Plasma (Wayland)** session and logs in;
  `echo "$XDG_SESSION_TYPE"` is `wayland`.
- Konsole/Kate/Dolphin/Spectacle launch as Kubuntu packages; Nix Firefox and
  Zotero start and integrate with the KDE file dialogs, clipboard and
  Wayland.
- Wofi opens, floats (centered rule) and launches both distro and Nix
  applications; Kröhnkite tiles real windows and every assigned shortcut
  works; the selected profile's named desktops exist. Verify Firefox, Zotero,
  Kate and Konsole launch on their assigned desktops and can be moved manually.
- **Nokara appears and works**: it sits between the panel spacers and shows the configured virtual desktops with the declared numbered indicators and spacing. Clicking an indicator
  switches desktops, the wheel scrolls and wraps around at both ends,
  middle-click opens Grid View, the settings dialog reflects the
  declarative values, and the add/remove-desktop context actions work.
  (The dialog's active/inactive text fields have a known upstream defect —
  they may start out empty even though the panel renders the configured
  `●`/`○` characters; see
  [validation notes](validation.md).) `journalctl --user -b` must show
  no Nokara QML import or execution errors. Upstream issue
  `n3thshan/nokara#1` reports spacing changes after a relogin on Plasma
  6.7.5 — verify the spacing persists across a `plasmashell` restart and
  another fresh login on Plasma 6.6.
- **Panel Colorizer loads from Nix into the distro shell**: it renders, its
  settings dialog opens, and `journalctl --user` shows no missing-symbol or
  QML import errors for `org.kde.plasma.panelcolorizer`. If the plugin
  fails to load because the distro Qt/Plasma lacks a symbol the Nix build
  references, that is a compatibility blocker to report (see the runbook's
  matrix) — not a silent failure.
- **Kara is gone**: it no longer renders, no longer loads and no longer
  appears in the activated Nix profile.
- Catppuccin Peach scheme, panel layout, wallpaper on all outputs, Konsole/Kate
  settings; lock/unlock uses the distro PAM stack.
- Audio, network, suspend/resume and external monitors.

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
the extension asset checks. Physical-host acceptance (touchscreen, sensors,
NVIDIA compute, docking) is a manual checklist in the runbook and is never
claimed from CI.

## Full deployment order

A full `scripts/apply [host]` uses the configured Kubuntu distro as its default
system baseline before configuring user state:

1. Validate the local `jonas` user, selected short hostname and configured Ubuntu version/codename/architecture
   release; run the read-only Kubuntu preflight.
2. Unless `--skip-system-upgrade` is explicitly supplied, run the guarded
   `scripts/upgrade-system` helper. It refreshes configured APT sources,
   simulates `apt-get --no-remove upgrade --with-new-pkgs`, and then presents
   the same conservative transaction for interactive confirmation. It never
   uses `-y`, `full-upgrade`, `dist-upgrade`, autoremove, forced package
   operations or an automatic reboot.
3. Stop with exit status 75 whenever `/run/reboot-required` is present.
   The gate runs before an upgrade, after APT, and after Ansible; Home Manager
   is not built or activated until those gates pass. Reboot and rerun the
   same apply command from the same checkout.
4. Run the local Ansible playbook with the selected host limit, existing
   become handling and vault options.
5. Build the pinned Home Manager activation package with
   `--no-update-lock-file`, activate it, and run read-only postflight.

The upgrade helper repeats the user, host, release and Kubuntu preflight
guards when invoked directly. A check-mode call
(`scripts/apply [host] --check --diff`) stops after Ansible simulation;
home-only skips both APT and Ansible; and `--skip-system-upgrade` skips only
the general APT transaction, not provisioning or reboot gates. Bootstrap and
scripts/check do not perform a system upgrade.

The package policy intentionally retains Ubuntu phasing and package holds.
Ansible continues to refresh metadata for repositories it manages, including
the Rounded Corners compatibility checks. APT reads every configured source,
including PPAs; package maintainer scripts can start or restart services and
otherwise affect the distro runtime. This is not a promise of zero service
disruption. APT and Git state are not rolled back if a later stage fails.

After a KWin, Plasma, Qt or KDE Frameworks package version changes, log out
and back in (or reboot when required) before graphical acceptance. The reboot
marker does not identify every stale-library/session case. Keep the
Rounded Corners/KWin compatibility guard and use its reported version
mismatch and documented package recovery path; do not bypass it by forcing
package removals or replacing Kubuntu's desktop runtime.

The weekly Kubuntu integration job upgrades a disposable VM before installing
Kubuntu and applying the Ansible profiles. It does not execute this wrapper,
and archive phasing, PPAs, host profiles and package timing prevent an exact
package-version parity claim. A matching subset of version diagnostics is
not CI parity. See [validation](validation.md) and
[automated updates](flake-updates.md).

KRunner is the default shortcut launcher; Wofi remains installed and manually launchable. Workspace history is provided by a pinned data-only KWin script. See [navigation acceptance](validation.md#krunner-and-workspace-navigation-acceptance).

## Release settings contract

The strict dependency-free Python loader `scripts/kubuntu-settings.py` accepts the documented mapping and double-quoted string values only. It rejects missing, duplicate, malformed and unsupported settings; JSON is passed as explicit Ansible extra-vars and a tab-delimited shell interface supplies the shared host guard. All deployment entry points validate the same settings before mutation. CI reads the same settings to select an official release image. The distro owns the graphical runtime; no change to Home Manager state version or pinned dependencies is implied by a release selection.
