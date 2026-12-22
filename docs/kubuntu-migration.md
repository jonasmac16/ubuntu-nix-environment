# Configured Kubuntu release: install, migration and recovery runbook

> Historical evidence below refers to the previous LTS rebase. It is not evidence of compatibility with the current settings. See `docs/validation.md` and `PLAN.md` for current gates.

The historical baseline was **Kubuntu 26.04 LTS** (Plasma 6.6 series; release
baseline Qt 6.10.2 / KF6 6.24, verified against the Resolute archive:
`plasma-workspace 4:6.6.4`, `sddm 0.21.x`, `qdbus-qt6 6.10.2-1`). The
distro owns the graphical stack. Home Manager provides user applications and
declarative desktop settings only; nothing Nix-built is loaded by distro
Plasma, KWin, SDDM or the KDE portals.

Two supported entry states exist:

1. **Clean installation matching `kubuntu-settings.yml`** — the supported baseline and the
   recommended path.
2. **Conversion of an existing machine** managed by this repository's
   retired Ubuntu-Server/Nix-Plasma architecture — an explicit, backed-up,
   audited procedure (below). Automatic in-place conversion is deliberately
   not implemented.

Nothing in this runbook stores secrets in Git: credentials live in the
user's home, the password manager, or the system key store, and are handled
at runtime only.

## 1. Clean installation path (preferred)

1. Download the official Kubuntu desktop image matching the validated settings and write a **bootable USB
   recovery medium** before starting; keep it usable for the whole rollout.
2. Install the configured release. **`kubuntu-desktop`** is the recommended package selection. The historical LTS metapackage (1.496 in Resolute) depends on SDDM,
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
4. Bootstrap Nix and apply:

   ```sh
   sudo apt-get install --yes git
   git clone --branch feat/kubuntu-release-tracking https://github.com/jonasmac16/ubuntu-nix-environment.git
   cd ubuntu-nix-environment
   ./scripts/bootstrap
   . /etc/profile.d/nix.sh
   ./scripts/check
   ./scripts/apply "$(hostname -s)" --check --diff
   ./scripts/apply "$(hostname -s)"
   ```

   `scripts/apply` runs the read-only Kubuntu preflight, the Ansible
   baseline verification, the pinned Home Manager build/activation and the
   read-only postflight. A dry run of the Ansible stage only:

   ```sh
   ./scripts/apply laptop-xps --check --diff
   ```

   `--check` never builds or activates Home Manager.
5. Log out and back in (in the distro Plasma Wayland session) so panel,
   theme, shortcut and KWin-script changes apply.

### What the clean install does *not* pre-verify

- **Panel Colorizer** is the one Nix-managed native extension (see the
  compatibility matrix): its plugin is compiled against the pinned
  Nix Qt/KF6/Plasma while the distro shell runs Plasma 6.6/Qt 6.10, so
  its actual loading and rendering is a mandatory live gate on the real
  host or VM — never claimed before it passes.
- **Nokara** is a pinned data-only applet (pure QML/JavaScript, no native
  library). Its upstream v1 metadata retains the legacy KF5
  `KPlugin.ServiceTypes` field; `home/desktop/extensions.nix` converts
  this to the required Plasma 6 top-level `KPackageStructure` field during
  the derivation patch phase. Its build artifacts are verified by
  `scripts/check`, but its rendering, desktop switching and settings
  persistence in the distro Plasma 6.6 shell are likewise a live gate.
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
| **Nokara** | `n3thshan/nokara` @ `bf0d003b856bfdb8b43d6767488e794bfbb03c2d` (flake input, rev-pinned) | `com.n3thshan.nokara` | **Pure QML/JavaScript** (`contents/ui/main.qml`, `DesktopRepresentation.qml`, `contents/config/main.xml` kcfg schema); no native library; `X-Plasma-API-Minimum-Version` 6.6 | **Data-only, Home Manager-managed**: `home/desktop/extensions.nix` copies only `metadata.json` and `contents/` into the store and links it as user data at `~/.local/share/plasma/plasmoids/com.n3thshan.nokara` — no profile package, no QML import-path entry, no Ansible package. Replaces the retired Kara applet in the top panel (Kickoff → Nokara → Window Title). | **Shipped as user data; live test mandatory and pending** on Plasma 6.6. Imports only distro-owned modules (`org.kde.taskmanager`, Plasma5Support, KCM, KConfig); a missing distro QML dependency is a separate, minimal Ansible change, never a Nix runtime injection. Upstream issue `n3thshan/nokara#1` (spacing lost after relogin on Plasma 6.7.5) is a targeted persistence check on Plasma 6.6, not a reason for a speculative patch. |
| **Panel Colorizer** | `luisbocanegra/plasma-panel-colorizer` `v8.0.0` via nixpkgs (CMake build against the Nix `plasma-desktop`) | `luisbocanegra.panel.colorizer` | **Native C++ QML plugin** plus a self-contained Nix-wrapped Python helper (`contents/ui/tools/service.py`) | **Nix-managed by owner decision** (no Kubuntu package exists): plasma-manager's panel module installs the widget package into the profile, and `home/desktop/startup.nix` wires the compiled module's QML import path through Plasma's own `plasma-workspace/env` script; the declared v8 `globalSettings` schema applies to it | **Shipped from Nix; live load test mandatory and pending** (the plugin is compiled against the Nix Plasma 6.8/Qt 6.12 stack while the distro shell runs Plasma 6.6/Qt 6.10: if loading fails on missing symbols, report the exact error — the documented fallbacks are below). |

Policy: this widget is the **only** sanctioned Nix-built plugin that distro
Plasma loads — the repository owner's explicit decision, taken because no
`.deb` exists upstream and dropping the widget was not acceptable. The
compiled plugin carries the Nix Qt/KF6/Plasma in its RUNPATH, so distro
plasmashell mixes the Nix runtime for this one applet: `QML_IMPORT_PATH`
is appended (never prepended) with the profile's QML directory, which
contains only the unique `org/kde/plasma/panelcolorizer` module name, and
nothing distro-owned can be shadowed. Every other native extension must
still follow the distro-native route below. **If the plugin fails to load
on the real host** (for example `undefined symbol` from the distro
Qt 6.10), report the exact journal error and choose deliberately between:
keeping the widget absent (panel placeholder) until a compatible pin
exists, or an explicit, separately reviewed nixpkgs pin update — never an
untested silent change.

### Distro-native route for any other native extension

For any future extension with native code **other than** the one sanctioned
Nix-managed widget above, build the upstream source into a `.deb` against the
**installed** Kubuntu development headers (`kwin-dev`, `libplasma-dev`,
`libkf6taskmanager-dev`, `extra-cmake-modules`), for example with
`debuild`/`dpkg-buildpackage` in a clean build chroot of the same release:

1. Pin the upstream source revision (matrix above).
2. Build and sign the package; record the exact binary package versions.
3. Install it with apt, not into `/usr/local` and not as untracked files.
4. Add an Ansible task (or a documented manual check) verifying the
   package's presence, and re-run the extension live tests.

If a widget cannot be built this way, keep the blocker documented; only the
one owner-approved extension above may deviate to the Nix route.

Pure-data extensions (no native code) need none of this: they are installed
as pinned user assets under `~/.local/share` and are discovered by the
distro shell through the standard XDG paths, as Nokara, Window Title and
PlasMusic Toolbar are.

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

1. A VM matching the configured Kubuntu release: clean install, full apply twice (the second run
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
  **only**. It does not revert apt packages, the Kubuntu desktop, OEM
  kernel modules, PAM, SDDM or network configuration.
- **Distro changes** (Kubuntu packages, the OEM camera stack, NVIDIA
  compute drivers) are reverted with apt (`apt history`, `apt-get
  install --reinstall`, previous package versions) and a reboot into the
  previous kernel (`linux-image-generic` remains the GRUB rollback entry
  after the camera migration).
- Before any risky change: current package versions
  (`dpkg-query -W`), a filesystem snapshot or backup, the recovery medium,
  and a confirmed fallback login.


## Conservative system upgrade and reboot recovery

A full deployment now refreshes APT metadata and runs the interactive
`apt-get --no-remove upgrade --with-new-pkgs` policy before Ansible.
The simulation is shown first. Review the proposed changes and confirm at
the APT prompt; do not treat the command as harmless to running services,
because configured third-party sources and package maintainer scripts take
part in the transaction. Package removals are prohibited by APT, and the
script does not automatically accept the prompt.

If `/run/reboot-required` exists before the transaction, after APT, or after
Ansible, apply stops with exit status 75 before Home Manager activation.
Reboot manually, log in as `jonas`, return to the same repository checkout
and rerun the same apply command. The Git fast-forward and any completed APT
transaction are retained; this is a resume, not a rollback. Home-only mode
does not attempt the upgrade and only warns about a pending reboot.

Use `--skip-system-upgrade` only when intentionally applying Ansible and
Home Manager without the general package upgrade. It does not bypass
preflight, reboot checks, Ansible compatibility guards or hardware gates.
Use `--check --diff` to inspect Ansible changes without an APT transaction,
normal provisioning or Home Manager activation.

If the Rounded Corners effect no longer matches the installed KWin package,
do not force a KWin upgrade or remove the effect to make the apply pass.
Review the reported versions and package origin, use a supported compatible
effect package, and reboot/log out as required before retrying. The updater
never forces held or phased packages. APT, kernel and Git changes require
their own recovery procedure; Home Manager generation rollback affects only
the user profile.

For KRunner and workspace navigation migration and rollback, follow the [navigation acceptance procedure](validation.md#krunner-and-workspace-navigation-acceptance).

## Release iteration

Edit the three release identity fields in `kubuntu-settings.yml`; run `python3 scripts/kubuntu-settings.py` and verify the official release image and archive. Revalidate package paths, signing keys, vendor suites, native and data-only extensions and each host's hardware before deployment. Run the disposable CI and the live acceptance matrix; record results in `docs/validation.md`. Keep the lock unchanged unless a demonstrated compatibility issue requires a pin change. A settings edit does not upgrade the OS or certify compatibility. The historical IPU7 OEM mapping must not be used on an unvalidated release.
