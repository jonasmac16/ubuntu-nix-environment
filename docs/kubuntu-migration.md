# Kubuntu 26.04 rebase: install, migration and recovery runbook

This repository targets **Kubuntu 26.04 LTS** (Plasma 6.6 series; release
baseline Qt 6.10.2 / KF6 6.24, verified against the Resolute archive:
`plasma-workspace 4:6.6.4`, `sddm 0.21.x`, `qdbus-qt6 6.10.2-1`). The
distro owns the graphical stack. Home Manager provides user applications and
declarative desktop settings only; nothing Nix-built is loaded by distro
Plasma, KWin, SDDM or the KDE portals.

Two supported entry states exist:

1. **Clean Kubuntu 26.04 installation** — the supported baseline and the
   recommended path.
2. **Conversion of an existing machine** managed by this repository's
   retired Ubuntu-Server/Nix-Plasma architecture — an explicit, backed-up,
   audited procedure (below). Automatic in-place conversion is deliberately
   not implemented.

Nothing in this runbook stores secrets in Git: credentials live in the
user's home, the password manager, or the system key store, and are handled
at runtime only.

## 1. Clean installation path (preferred)

1. Download the Kubuntu 26.04 LTS amd64 image and write a **bootable USB
   recovery medium** before starting; keep it usable for the whole rollout.
2. Install Kubuntu 26.04. **`kubuntu-desktop`** (metapackage 1.496 in
   Resolute) is the recommended package selection: it depends on SDDM,
   `plasma-workspace`, `plasma-session-wayland` (which installs
   `/usr/share/wayland-sessions/plasma.desktop`), `kwin-wayland`,
   `plasma-integration`, `polkit-kde-agent-1`, `xdg-desktop-portal-kde`,
   and recommends `konsole`, `kate`, `dolphin`, `kde-spectacle`,
   `systemsettings`. A smaller, explicitly chosen Plasma selection is
   acceptable if it provides every package the Ansible baseline play
   verifies.
3. Create the `jonas` administrator account. Confirm SDDM login and a
   working **distro Plasma (Wayland)** session, and confirm a fallback
   login path works **before** any repository change: a second
   administrator account and a virtual console (Ctrl+Alt+F3) must both be
   able to log in.
4. Bootstrap Nix, build and install the Kubuntu-native Kara package, then
   apply:

   ```sh
   sudo apt-get install --yes git
   git clone https://github.com/jonasmac16/ubuntu-nix-environment
   cd ubuntu-nix-environment
   ./scripts/bootstrap
   . /etc/profile.d/nix.sh
   ./scripts/build-kara-deb
   sudo apt install ./.cache/kara-deb/kara_1.0.0+git20260319.cde610-1_amd64.deb
   ./scripts/check
   ./scripts/apply <workstation-orcrb|laptop-xps|laptop-xps-2in1>
   ```

   `scripts/apply` runs the read-only Kubuntu preflight (which verifies the
   installed Kara package against `packaging/kara/source.env`), the Ansible
   baseline verification, the pinned Home Manager build/activation and the
   read-only postflight. A dry run of the Ansible stage only:

   ```sh
   ./scripts/apply laptop-xps --check --diff
   ```

   `--check` never builds or activates Home Manager.
5. Log out and back in (in the distro Plasma Wayland session) so panel,
   theme, shortcut and KWin-script changes apply.

### What the clean install does *not* pre-verify

- **Kara** is now a Kubuntu-native Debian package (see the compatibility
  matrix): the pinned upstream revision has been selected for the Plasma 6.6
  API line, but `scripts/build-kara-deb` is a hard build gate that must
  actually pass on Kubuntu 26.04, and the widget's real loading and
  rendering in a Plasma session is a separate mandatory live gate on the
  actual host or VM — neither is ever claimed before it passes.
- **Panel Colorizer** is the remaining Nix-managed native extension (see the
  compatibility matrix): its plugin is compiled against the pinned
  Nix Qt/KF6/Plasma while the distro shell runs Plasma 6.6/Qt 6.10, so
  its actual loading and rendering is a mandatory live gate on the real
  host or VM — never claimed before it passes.
- The NVIDIA compute driver on `workstation-orcrb` stays a deliberate
  manual choice; inspect `lspci -nnk`, `ubuntu-drivers list --gpgpu` and
  `nvidia-smi` before installing anything.

## 2. Conversion path (existing repo-managed host)

Use only with a complete, tested backup. Preferred alternative: clean
install and restore user data.

### 2.1 Back up first

- `/home/jonas` in full: KDE dotfiles (`~/.config`, `~/.local/share`),
   Konsole/Kate state, Firefox and Zotero profiles, databases, attachments,
   SSH/Git keys, application state.
- The list of installed apt packages (`dpkg-query -W -f='${Package}\n'`) and
   the current `flake.lock` generation link (`home-manager generations`).
- Any machine-specific configuration (netplan files, custom unit files)
   outside this repository's ownership.
- Verify the backup is restorable before touching the system.

### 2.2 Convert the OS base

Perform the desktop transition with the graphical target stopped (a
`kubuntu-desktop` install onto a live Server session can pull in
conflicting state) and with the recovery medium connected:

```sh
sudo apt-get update
sudo apt-get install --yes kubuntu-desktop
sudo dpkg-reconfigure sddm      # select sddm as the display manager
```

Review the resolver output: it must not remove the generic kernel or the
camera packages installed by the OEM play. Reboot into the SDDM login and
confirm the distro **Plasma (Wayland)** session works **before** applying
the repository. Keep the X11 session choice as the built-in fallback.

### 2.3 Remove the legacy repository-managed artifacts

Every file below was created by the retired architecture. Before removing
one, check its ownership and provenance: `dpkg -S <path>` (empty output
means no package owns it), `ls -l` for unexpected administrators' edits,
and a timestamped copy under your backup. **Never delete a file that a
package owns or that an administrator has modified.**

| Legacy artifact | Owned by | Procedure |
| --- | --- | --- |
| `/usr/local/share/wayland-sessions/plasma-nix.desktop` | this repository | Delete after confirming no other Nix session is wanted; SDDM's `SessionDir` scanning of `/usr/local` then finds nothing. |
| `/etc/sddm.conf.d/10-workstation.conf` | this repository | Delete. Kubuntu's packaged SDDM defaults apply afterwards; confirm `sddm --example-config`-based defaults and greeter startup. |
| `/etc/pam.d/kde` | this repository — **and it shadows Kubuntu's `/usr/lib/pam.d/kde`** (from `libkscreenlocker6`) | Delete the `/etc` copy so the distro lock-screen PAM service applies. If `/usr/lib/pam.d/kde` was also altered, restore it with `sudo apt-get install --reinstall libkscreenlocker6`. Verify lock/unlock and password unlock with a second admin account and a TTY available before the next reboot. |
| `/etc/tmpfiles.d/nix-pam.conf` | this repository | Delete; after the reboot `/run/wrappers/bin/unix_chkpwd` is no longer recreated. |
| `/etc/tmpfiles.d/non-nixos-gpu.conf` | this repository | Delete; after the reboot `/run/opengl-driver` is no longer recreated and Kubuntu's Mesa is the only GL provider. |
| `/run/wrappers/bin/unix_chkpwd` | volatile `/run` (recreated by the tmpfiles file above) | Disappears after the tmpfiles removal and a reboot; no manual action. |
| `/run/opengl-driver` | volatile `/run` (recreated by the tmpfiles file above) | Disappears after the tmpfiles removal and a reboot; no manual action. |
| `/etc/netplan/50-network-manager.yaml` | this repository | Optional: Kubuntu's desktop default is NetworkManager already, so the file is redundant. Check `sudo netplan get all` for device-level `networkd` overrides (which would need separate migration), then remove it in a change window where a brief network restart is acceptable, or leave it — it matches the Kubuntu default. |
| `~/.local/share/workstation/{desktop,gpu-drivers}` | Home Manager symlinks | Removed automatically by the next activation once the new configuration drops them; verify with `ls -la ~/.local/share/workstation` afterwards and remove leftovers by hand only after confirming they point into `/nix/store`. |

Reboot, then run `./scripts/apply <host>`. The Ansible baseline play fails
closed while any of the persistent legacy files above is still present; the
message names the exact file.

## 3. Extension compatibility matrix

Built from direct inspection of the pinned sources and the generated
profile. "Live test" means fresh login, restart, repeated activation, all
assigned shortcuts and — for the tiler — real window tiling on the actual
Kubuntu 26.04 / Plasma 6.6 host or VM.

| Extension | Pinned source | Applet/script ID | Composition | Route | Status on Plasma 6.6 |
| --- | --- | --- | --- | --- | --- |
| Kröhnkite | Codeberg `anametologin/Krohnkite` `0.9.9.2` via nixpkgs (`KWin/Script`, build-time tsc/kpackagetool6 only) | `krohnkite` | Declarative QML/JS, no native library; `X-Plasma-API: declarativescript`, minimum version 6.0 | User data: `~/.local/share/kwin/scripts/krohnkite` | **Shipped; live test pending** on KWin 6.6 (never verified in a Kubuntu session here). Meta+Return set-master is the script's own default; the six custom bindings are written to `kglobalshortcutsrc`. |
| Window Title Fork | `harunkrl/plasma6-window-title-applet` @ `bd470d2f8b860b28795f9c8a73aec1b98924c5d0` (flake input) | `org.kde.windowtitle` | Pure QML; standard `org.kde.plasma.*`/`taskmanager` imports | User data: `~/.local/share/plasma/plasmoids/org.kde.windowtitle` | **Shipped; live test pending.** The fork carries the private-API fixes required since Plasma 6.6, which is why this fork is pinned. |
| PlasMusic Toolbar | `ccatterina/plasmusic-toolbar` `v4.3.1` via nixpkgs (`stdenvNoCC` data copy) | `plasmusic-toolbar` | Pure QML/JS, no native library | User data: `~/.local/share/plasma/plasmoids/plasmusic-toolbar` | **Shipped; live test pending** (MPRIS integration against distro `mpv`/media players). |
| Dracula color scheme / Konsole scheme | `dracula/gtk` @ `71640b9456110f3bac2130d0b387a3154a9fb4d2` via nixpkgs `dracula-theme` (data files only) and dracula/konsole @ `d525667c` (fetchurl) | `Dracula` | Pure theme data | User data: `~/.local/share/color-schemes`, `~/.local/share/konsole` | Applied declaratively (`kdeglobals`, `konsolerc`, `katerc`); **live confirmation pending** that distro `plasma-apply-colorscheme` picks the user scheme up on login. |
| **Kara** | `dhruv8sh/kara` @ `cde610dbb70cfc5d08ed0405b9ab2b01ce4aad13` pinned in **`packaging/kara/source.env`** (with package version `1.0.0+git20260319.cde610-1` and the orig-archive SHA-256) | `org.dhruv8sh.kara` | **Native C++ QML plugin** (`plugin/windowmodel.cpp`, linked to `KWin::kwin`, `PW::LibTaskManager`, `Plasma::Plasma`, `Plasma::Activities`) | **Kubuntu-native Debian package**: `packaging/kara/debian` + `scripts/build-kara-deb` build it against the installed Resolute Qt6/KF6/Plasma/KWin stack; the administrator installs the unsigned `.deb` under `/usr` before apply; the panel keeps the applet ID while the flake overlay neutralizes plasma-manager's automatic Nix `kara` install, so the profile carries no Kara file | **Packaging added; build on Kubuntu 26.04 still an unrun hard gate.** The pinned revision precedes the Plasma 6.7 per-screen desktop API changes and the Plasma 6.8 X11-task removal, compiling against the 6.6-era public LibTaskManager/KWindowSystem APIs — but source inspection is not build proof, and the live load test is pending. Neither is claimed before it passes on the real host/VM. |
| **Panel Colorizer** | `luisbocanegra/plasma-panel-colorizer` `v8.0.0` via nixpkgs (CMake build against the Nix `plasma-desktop`) | `luisbocanegra.panel.colorizer` | **Native C++ QML plugin** plus a self-contained Nix-wrapped Python helper (`contents/ui/tools/service.py`) | **Nix-managed by owner decision** (no Kubuntu package exists): plasma-manager installs the package into the profile; the compiled module resolves through the `plasma-workspace/env` script; the declared v8 `globalSettings` schema applies to it | **Shipped from Nix; live load test mandatory and pending** (the plugin is compiled against the Nix Plasma 6.8/Qt 6.12 stack while the distro shell runs Plasma 6.6/Qt 6.10; panel coloring must be confirmed visually). |

Policy: **Panel Colorizer is the only sanctioned Nix-built plugin that
distro Plasma loads** — the repository owner's explicit decision, taken
because no `.deb` exists upstream and dropping the widget was not
acceptable. Its compiled plugin carries the Nix Qt/KF6/Plasma in its
RUNPATH, so distro plasmashell mixes the Nix runtime for this one applet:
`QML_IMPORT_PATH` is appended (never prepended) with the profile's QML
directory, which contains only the one unique module name, and nothing
distro-owned can be shadowed. Kara followed this route until 2026-12 and
now demonstrates the distro-native route instead; moving it back to Nix
would be a new owner decision with its own documented trade-off. **If the
plugin fails to load on the real host** (for example `undefined symbol`
from the distro Qt 6.10), report the exact journal error and choose
deliberately between: keeping the widget absent (panel placeholder) until
a compatible pin exists, or an explicit, separately reviewed nixpkgs pin
update — never an untested silent change.

### Distro-native route for native extensions (Kara is the worked example)

Any extension with native code other than Panel Colorizer must be built into
a `.deb` against the **installed** Kubuntu development headers and installed
with apt — never into `/usr/local`, never as untracked files, and never
from Nix. Kara implements exactly this route; the same steps apply to any
future widget:

1. Pin the upstream source revision, the expected package version and the
   orig-archive SHA-256 in a single provenance file
   (`packaging/kara/source.env`), and add Debian packaging
   (`packaging/kara/debian`). The Resolute dependency set is the one
   `debian/control` declares: `extra-cmake-modules`, `qt6-base-dev`,
   `qt6-declarative-dev`, `libkf6i18n-dev`, `libkf6service-dev`,
   `libkf6windowsystem-dev`, `libplasma-dev`, `libplasmaactivities-dev`,
   `plasma-workspace-dev`, `kwin-dev`, `pkg-config`, `libdrm-dev`. Note
   that **Resolute supplies LibTaskManager through `plasma-workspace-dev`**
   — there is no separate `libkf6taskmanager-dev` package; an earlier
   revision of this runbook referenced one and was invalid.
2. Build with `scripts/build-kara-deb` on Kubuntu 26.04 amd64, preferably
   in a clean Resolute build chroot/VM: it verifies the pinned source and
   archive hash, runs `dpkg-checkbuilddeps` (missing dependencies are
   reported, never auto-installed), probes that every `find_package`
   resolves under `/usr`, and builds unsigned with
   `dpkg-buildpackage -us -uc`. The script gates on Lintian errors, on
   unresolved `${qml6:Depends}`/`${shlibs:Depends}` substitutions, and on
   any `/nix/store` RPATH/RUNPATH or resolved library. A native
   compile/API failure is a stop gate: fix it with a minimal reviewed
   patch under `packaging/kara/debian/patches/` or report the blocker —
   never a Kubuntu desktop upgrade, never a PPA.
3. Inspect the Lintian report and `build-provenance.txt` the script leaves
   in `.cache/kara-deb/`, then install with
   `sudo apt install ./kara_<version>_amd64.deb`, letting apt resolve the
   generated shared-library and QML runtime dependencies (including the
   distro-owned `libkf6windowsystem6` and `plasma-workspace`'s
   `org.kde.taskmanager` module). Artifacts copied between hosts must be
   signed with a runtime-provided local signing key and the signature
   verified before installation; never commit keys, artifacts or build
   trees.
4. Verify the installed package — the Ansible baseline play and
   `scripts/check-kubuntu` do this automatically from the shared
   provenance file: the exact version, dpkg-owned plasmoid and QML-module
   files, sanitized `ldd` resolution, and `kpackagetool6` discovery from
   `/usr/share/plasma/plasmoids` — and re-run the extension live tests.
   Rebuild and retest whenever Kubuntu moves outside the Plasma 6.6 / Qt
   6.10 ABI baseline the build was made against; the package never holds
   back normal Kubuntu updates by itself.

If a widget cannot be built this way, keep the blocker documented; only
Panel Colorizer above may deviate to the Nix route.

## 4. Manual hardware checklist (per host; never claimed from CI)

Run on the real machine after the first successful apply and login:

- `laptop-xps`: Wi-Fi/Bluetooth, brightness keys, suspend/resume, lid,
  microphone/speakers, webcam through the relay device; the OEM IPU7
  camera safeguards (TPM/LUKS guards, package candidate/ABI audits and
  the simulated transaction) are enforced by the camera play and
  `scripts/check-static` scoping tests.
- `laptop-xps-2in1`: touchscreen, pen (if present), tablet-mode switch,
  screen auto-rotation via `iio-sensor-proxy`, keyboard disable in tablet
  mode, touchpad, HiDPI, suspend/resume, external displays and docking.
- `workstation-orcrb`: Intel-driven displays, external monitor modes and
  refresh rates, NVIDIA RTX 5060 Ti **compute-only** behavior
  (`nvidia-smi`, intended workload), no NVIDIA display-provider takeover.
- All hosts: SDDM login after reboot, screen lock/unlock with the distro
  PAM stack, TTY/recovery access, `apt` upgrades, and the rollback
  procedure below demonstrated or explicitly marked untested.

The full Plasma session checks (portals, file chooser, clipboard, Wayland
integration of Nix applications, four virtual desktops, panel layout,
Kröhnkite tiling, Konsole/Kate settings, wallpaper on all outputs) run in
the same sessions. `scripts/check-kubuntu` (full mode, inside a graphical
login) automates the mechanical part; its session warnings are
report-only.

## 5. Rollout order

1. A Kubuntu 26.04 VM: clean install, full apply twice (the second run
   must report no unplanned changes; Ansible convergence `changed=0`
   outside the apt cache interval), `--check --diff` inspection, and the
   session checklist.
2. One physical laptop (prefer the simpler XPS), after its checklist.
3. The convertible and the workstation, after their hardware-specific
   checks.

Never switch all hosts in one unattended batch.

## 6. Rollback boundaries

- **Home Manager rollback** (`home-manager generations`, run the desired
  generation's `activate`) reverts user configuration and user data links
  **only**. It does not revert apt packages, the Kubuntu desktop, the
  Kara native package, OEM kernel modules, PAM, SDDM or network
  configuration.
- **Kara (native package)** rolls back with dpkg itself: `apt history`
  shows the install, `sudo apt install kara=<version>` reinstalls a
  previous version, and removing the package leaves the panel placeholder
  until it is reinstalled. **Activating a Home Manager generation that
  predates the 2026-12 native-package change would restore the retired,
  unsupported Nix Kara wiring** (a `org.dhruv8sh.kara` plasmoid and
  `org/dhruv8sh/kara` QML module inside the profile, loaded through the
  profile's QML import path) — that is not a supported rollback. Old Nix
  generations are never expired as an apply side effect; any generation
  cleanup is an explicit administrator action after a verified
  native-package generation exists. If a stale
  `~/.config/plasma-workspace/env/kara.sh` from upstream's own installer
  exists on a host, remove it by hand — no script in this repository
  deletes files.
- **Distro changes** (Kubuntu packages, the OEM camera stack, NVIDIA
  compute drivers) are reverted with apt (`apt history`, `apt-get
  install --reinstall`, previous package versions) and a reboot into the
  previous kernel (`linux-image-generic` remains the GRUB rollback entry
  after the camera migration).
- Before any risky change: current package versions
  (`dpkg-query -W`), a filesystem snapshot or backup, the recovery medium,
  and a confirmed fallback login.
