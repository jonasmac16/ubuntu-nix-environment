# Kubuntu Nix Environment

Kubuntu **26.04 LTS / amd64** workstation configuration for `jonas`:

- `workstation-orcrb`: Intel-driven displays; NVIDIA RTX 5060 Ti for compute.
- `laptop-xps`: 2024 Dell XPS 13 9350 (Core Ultra 200V) with integrated graphics
  and the Intel IPU7 MIPI camera.
- `laptop-xps-2in1`: Dell XPS 13 7390 2-in-1 with integrated graphics.

## Desktop

**Kubuntu SDDM → distro Plasma (Wayland) → KWin with Kröhnkite.** Kubuntu
owns the complete desktop runtime: Plasma, KWin, KDE Frameworks, Qt, KIO,
portals, SDDM, PAM and the KDE applications (Konsole, Kate, Dolphin,
Spectacle, System Settings). Nothing Nix-built is loaded into distro Plasma
processes — there is no custom session entry, no Nix-supplied portal and no
Nix PAM integration.

Home Manager and plasma-manager own the user side: independent applications
(Firefox, Zotero, Wofi, developer tools), declarative desktop settings
(panels, window rules, global shortcuts, virtual desktops, themes,
Konsole/Kate preferences) and **data-only** extension assets under
`~/.local/share`, discovered by the distro shell through standard XDG
paths.

The floating top panel contains Kickoff, Kara, Window Title Fork, flexible
spacing, PlasMusic Toolbar, system tray and clock. Panel Colorizer supplies
Dracula panel colors. Plasma uses the official Dracula color scheme with
Breeze components; Kate and Konsole also use Dracula. Wofi uses matching
CSS.

> **Extension ownership:** Kröhnkite, Window Title and PlasMusic Toolbar are
> pure data and ship as pinned user assets under `~/.local/share`. **Kara
> contains a native Qt plugin and has no upstream Kubuntu package, so it is
> built as a Debian package against the installed Kubuntu Qt/KF6/Plasma
> stack** (`packaging/kara` holds the packaging and the pinned
> source/version provenance; `scripts/build-kara-deb` builds it; the
> administrator installs the inspected `.deb` before apply, and Ansible plus
> the preflight verify the installed package/version). Distro `plasmashell`
> loads Kara only from `/usr/share/plasma/plasmoids`; no Kara file and no
> `/nix/store` RUNPATH exists in the Nix profile — see
> [the Kara native package](#kara-native-package) and the
> [compatibility matrix](docs/kubuntu-migration.md#3-extension-compatibility-matrix).
> **Panel Colorizer is the only remaining Nix-built plugin** (no Kubuntu
> package exists upstream): by the repository owner's decision, plasma-manager
> installs its pinned package, and a Home Manager-managed
> `~/.config/plasma-workspace/env/nix-native-extensions.sh` script adds the
> profile's QML import path for the Plasma session. It is compiled against
> the pinned Nix Qt/KF6/Plasma, so loading on the distro Plasma 6.6 / Qt 6.10
> shell is a mandatory live gate; see the same matrix.

The default wallpaper is [347106.jpg from GetWallpapers](https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg),
a hash-verified 3840×2160 JPEG downloaded during the build. No login-time download
is needed. The repository references the image rather than redistributing it.

| Shortcut | Action |
| --- | --- |
| Meta+Space | Wofi application launcher (`drun`) |
| Meta+Shift+Return | Konsole (Kubuntu binary) |
| Alt+F2 | KRunner |
| Meta+Return | Kröhnkite: make master (script default) |
| Meta+Alt+H / L | Kröhnkite: focus left / right |
| Meta+J / K | Kröhnkite: focus down / up |
| Meta+Alt+T / M | Kröhnkite: tile / monocle layout |
| Meta+Alt+D | Kröhnkite: decrease |
| Meta+Alt+R / Meta+Alt+Shift+R | Kröhnkite: rotate / rotate part |

Wofi uses its documented normal-window mode, a KWin placement rule (verified
against the KWin 6.6 `PlacementPolicy` enum: centered = 5) and a Kröhnkite
floating exception. Both distro and Nix application entries are visible to
it.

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

Start from a working **Kubuntu 26.04** desktop (`kubuntu-desktop` or an
equivalent, explicitly chosen Plasma selection), with an existing `jonas`
administrator account and a tested fallback login (second admin account and
a TTY). On a host previously managed by this repository's retired
Ubuntu-Server/Nix-Plasma setup, complete
[the audited migration](docs/kubuntu-migration.md) first; the Ansible
baseline play refuses to run while the legacy artifacts are present.

```sh
./scripts/bootstrap
# Bootstrap cannot modify the calling shell; load Nix into it now:
. /etc/profile.d/nix.sh
# Build and install the Kubuntu-native Kara package (once per host, and
# again after any rebuild; it is a deployment prerequisite for apply):
./scripts/build-kara-deb
sudo apt install ./.cache/kara-deb/kara_1.0.0+git20260319.cde610-1_amd64.deb
./scripts/check
./scripts/apply laptop-xps
```

The exact Kara package version — and the pinned source revision and
orig-archive SHA-256 behind it — live in
[the Kara native package](#kara-native-package); the command above must
use the version `packaging/kara/source.env` declares. `scripts/apply`
verifies that the installed package matches before doing anything else,
both in the preflight and in the Ansible play, and never builds or installs
it itself.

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
   (`scripts/check-kubuntu --preflight`), including the installed
   Kubuntu-native Kara package at the pinned version.
2. **Ansible** — verifies the distro-owned Kubuntu stack (packages, session
   entry points, display-manager selection, distro PAM, base services), the
   completed migration, and the installed native Kara package/version and
   its packaged provenance; applies only the minimal host extras
   (the 2-in-1's `iio-sensor-proxy`, and the separately scoped `laptop-xps`
   camera play).
3. **Home Manager** — builds and activates the pinned generation for the
   host (`--no-update-lock-file`).
4. **Postflight** — read-only checks against the activated profile.

`./scripts/apply <host> --check --diff` runs the Ansible playbook simulation
only; Home Manager is never built or activated with `--check`.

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
applications and the one Nix-managed extension applet (Panel Colorizer);
Kara is not part of that path at all — the distro shell discovers it from
the native package's `/usr/share/plasma/plasmoids` payload. The extension's
compiled QML module resolves through Plasma's own
`~/.config/plasma-workspace/env/nix-native-extensions.sh` (sourced by
`startplasma`); the global session variables stay free of Qt, QML and portal
paths, which `scripts/check` enforces. plasma-manager's generated startup
scripts run through the pinned-Bash autostart runner and call Kubuntu's
packaged tools (`plasma-apply-*`, `qdbus6` through a user-local wrapper,
`/usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons`). The generated file
chain is verified by `scripts/check`; the live login behavior is part of the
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

## Kara native package

Kara (`org.dhruv8sh.kara`) is a native C++/QML Plasma widget. It is **not**
part of `kubuntu-desktop`, has no upstream Debian package, and is never
built from or loaded by Nix in this repository. It is built into a Debian
package against the **installed** Kubuntu 26.04 Qt6/KF6/Plasma/KWin stack
and installed as an explicit, dpkg-tracked deployment prerequisite before
`scripts/apply`.

**Provenance.** `packaging/kara/source.env` is the single source of truth:

- Source: `https://github.com/dhruv8sh/kara` at revision
  `cde610dbb70cfc5d08ed0405b9ab2b01ce4aad13` (2026-03-19) — the revision
  immediately preceding the Plasma 6.7 per-screen desktop API changes and
  the Plasma 6.8 X11-task removal, whose X11/Wayland runtime split compiles
  against the Plasma 6.6-era public LibTaskManager/KWindowSystem APIs that
  Resolute ships.
- Package version: `1.0.0+git20260319.cde610-1` (also asserted by
  `debian/changelog`, which must stay in sync).
- The SHA-256 of the orig archive generated by `git archive` at that
  revision — *not* a Nix NAR hash.

`scripts/build-kara-deb`, the Ansible baseline play and
`scripts/check-kubuntu` all read this file; none of them duplicates the
version or revision.

**Build.** Run on Kubuntu 26.04 amd64 — preferably inside a clean Resolute
build chroot or VM, never inside `nix develop`:

```sh
sudo apt-get install --yes git build-essential dpkg-dev fakeroot \
  lintian pkg-kde-tools debhelper cmake extra-cmake-modules \
  qt6-base-dev qt6-declarative-dev libkf6i18n-dev libkf6service-dev \
  libkf6windowsystem-dev libplasma-dev libplasmaactivities-dev \
  plasma-workspace-dev kwin-dev pkg-config libdrm-dev plasma-workspace \
  qml6-module-org-kde-kcmutils qml6-module-org-kde-kirigami \
  qml6-module-org-kde-kquickcontrols qml6-module-org-kde-plasma-plasma5support
./scripts/build-kara-deb
```

The script: verifies Ubuntu 26.04/amd64 and a clean `/usr` toolchain (no
Nix compiler, CMake, pkg-config or Qt/QML path contamination); clones only
the pinned revision; regenerates the orig archive and verifies its committed
SHA-256; copies in the committed `debian/` packaging; runs
`dpkg-checkbuilddeps` (missing dependencies are reported, never
auto-installed); probes that every `find_package` resolves under `/usr`;
and builds with `dpkg-buildpackage -us -uc`. It then inspects the result
before anything is installed: Lintian over the `.changes` (errors are a stop
gate; remaining warnings must be resolved or justified), the expected
plasmoid/QML-module files, the generated `${shlibs:Depends}` +
`${qml6:Depends}` substitutions, and `readelf`/`ldd` checks that reject any
`/nix/store` RPATH/RUNPATH, resolved library or missing dependency. It never
uses `sudo`, never runs upstream's `install.sh`, and never restarts Plasma.
Artifacts (`.dsc`, orig and Debian tarballs, `.deb`, `.buildinfo`,
`.changes`, the Lintian report and `build-provenance.txt` with the exact
build-input package versions) land in the git-ignored `.cache/kara-deb/`.

**Install.** The administrator installs the inspected artifact:

```sh
sudo apt install ./.cache/kara-deb/kara_1.0.0+git20260319.cde610-1_amd64.deb
```

apt resolves the generated runtime dependencies (Qt/KF6/Plasma libraries
and the scanned QML modules, including the distro-owned
`libkf6windowsystem6` and `plasma-workspace`'s `org.kde.taskmanager`
module). The package is installed under `/usr` — never `/usr/local` — and
is fully dpkg-tracked; no package holds are set, so normal Kubuntu updates
keep flowing.

**Artifacts copied between hosts** must be signed with a runtime-provided
local signing key (for example `debsign`/`dpkg-sig` with the administrator's
own key, or a detached `sha256sum … | gpg --detach-sign`) and the signature
verified on the receiving host before `apt install`. Signing keys are
administrator tooling: never commit them, never commit the artifacts, and
`.cache/` stays ignored.

**A native compile/API failure is a stop gate.** If the pinned source does
not build against Kubuntu 26.04 (Resolute), either add a minimal, reviewed
compatibility patch under `packaging/kara/debian/patches/` (quilt format,
with DEP-3 headers) or report the blocker — never upgrade Kubuntu's desktop
or use a PPA, and do not proceed to the Home Manager change until the
native build passes. `scripts/check` does **not** compile the native
package; the build gate runs only on Kubuntu.

**Rebuild policy.** Kara is built against the Resolute ABI baseline
(Plasma 6.6 / KF6 6.24 / Qt 6.10). If Kubuntu moves outside that baseline —
for example a Plasma 6.7+ update — the widget must be re-evaluated: rebuild
against the updated headers with the same command, re-run the Lintian and
ELF inspections, and repeat the live Plasma checks before updating the pin.
Rebuilding the same pinned source and packaging is reproducible at the
source/provenance level; byte-level differences in the Debian metadata
(tarball mtimes, `.changes`) are normal and are explained by
`build-provenance.txt`, never by hidden source changes.

**Rollback limits.** The native package rolls back with dpkg itself
(`apt history`, `apt install kara=<version>`, or removing it and accepting
the panel placeholder). A Home Manager rollback does *not* manage it. In
the other direction: activating a Home Manager generation that predates
this change would restore the retired, unsupported Nix Kara wiring
(`org.dhruv8sh.kara` plasmoid plus `org/dhruv8sh/kara` QML module in the
profile) — that is **not** a supported rollback; the supported path is the
current generation plus dpkg-managed Kara. Old Nix generations are never
expired as an apply side effect; any cleanup is an explicit administrator
action after a verified native generation exists. If a stale
`~/.config/plasma-workspace/env/kara.sh` from upstream's own installer
exists, remove it by hand — no script in this repository deletes files.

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
pinned explicitly in `home/research.nix`. Ubuntu security/package upgrades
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
[documented in the runbook](docs/kubuntu-migration.md#6-rollback-boundaries).

## Validation (no VM or container)

```sh
./scripts/check
```

This runs shell syntax checks, ShellCheck, shfmt, nixfmt, YAML lint, Ansible
syntax and lint, per-host inventory checks, the retired-task guard, the
camera-scoping assertions, deployment orchestration tests, and
`nix flake check`. Flake checks build all three Home Manager profiles and
verify, against the actual generated outputs: that the profile contains no
Nix KDE runtime, session or portal override — and no Kara plasmoid or QML
module while the generated panel layout keeps the `org.dhruv8sh.kara`
applet ID (Panel Colorizer is the only Nix-native extension left); that
generated startup scripts reference only distro commands; extension
metadata and applet IDs; theme assets; the wallpaper decode; the hotkey
desktop entry; and a sandboxed KConfig-writer run that checks
byte-for-byte idempotence, preservation of an
unrelated user key, the exact `kwinrc`/`kwinrulesrc` (KWin 6.6 centered
placement = 5, force rule = 2)/`kglobalshortcutsrc`/`kdeglobals`/`konsolerc`/
`katerc` content and the Bash autostart retry semantics. It never activates
the real home profile. **`scripts/check` does not compile the native Kara
package**: that build gate runs only on Kubuntu 26.04 via
`scripts/build-kara-deb` (see above).

CI runs the same checks. Generic CI and the development host never execute
the real Kubuntu installer or a live KDE desktop, so bootstrap's download,
the distro-stack verification, the session environment and every graphical
extension are runtime steps that must be exercised on the target Kubuntu
host or VM. See [validation notes](docs/validation.md) for resolved
versions, upstream references, observed failures and the boundary of
testing, and [the migration runbook](docs/kubuntu-migration.md) for the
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

It verifies distro package presence and provenance, the Kubuntu-native Kara
package and its pinned version from `packaging/kara/source.env`, the session
entry points, the display-manager markers, the enabled base services, the
absence of legacy artifacts, the absence of any KDE runtime — and of any Kara
file — in the Nix profile, dpkg ownership and sanitized `ldd` resolution of
the installed Kara plugin, and extension discovery through `kpackagetool6`.
Its session-provenance checks report as warnings when no graphical session
is active.

After a real login, verify (the runbook's checklist has the full list):

- SDDM offers the distro **Plasma (Wayland)** session and logs in;
  `echo "$XDG_SESSION_TYPE"` is `wayland`.
- Konsole/Kate/Dolphin/Spectacle launch as Kubuntu packages; Nix Firefox and
  Zotero start and integrate with the KDE file dialogs, clipboard and
  Wayland.
- Wofi opens, floats (centered rule) and launches both distro and Nix
  applications; Kröhnkite tiles real windows and every assigned shortcut
  works; four virtual desktops exist.
- **Kara loads from the Kubuntu-native package into the distro shell, and
  Panel Colorizer loads from Nix**: both render, Kara's scrolling/desktop
  switching and window dragging work, their settings dialogs open, and
  `journalctl --user` shows no missing-symbol or QML import errors for
  `org.dhruv8sh.kara` / `org.kde.plasma.panelcolorizer`. A Panel Colorizer
  load failure because the distro Qt/Plasma lacks a symbol the Nix build
  references is a compatibility blocker to report (see the runbook's
  matrix) — not a silent failure. Kara failing despite a clean native build
  and clean `ldd` is a Plasma 6.6 API blocker to report the same way.
- Dracula scheme, panel layout, wallpaper on all outputs, Konsole/Kate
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
