# Validation and compatibility record

Reviewed 2026-12-02 after the Kubuntu rebase. Exact source revisions and
hashes live in `flake.lock`. The target is **Kubuntu 26.04 LTS**
(Resolute), with latest compatible packages from the pinned
`nixpkgs-unstable` branch for user-space applications only.

## Kubuntu rebase record (current architecture)

The desktop runtime is Kubuntu-owned Plasma 6.6; the Nix profile contains
user applications and configuration only. Verified facts behind the rebase:

- Kubuntu's `sddm` package ships `/etc/sddm/wayland-session`; the script
  (read from the Resolute `sddm 0.21.0+git20250502.4fe234b-2` packaging)
  sources `/etc/profile` and the user's `~/.bash_profile` (bash precedence
  chain), so Home Manager's generated `~/.bash_profile` → `~/.profile` →
  `hm-session-vars.sh` chain carries the Nix profile data directories into
  the distro Plasma session. `home-config` asserts the session-variable
  script exports no Qt/QML/KDE/portal paths.
- The Resolute archive publishes `plasma-workspace 4:6.6.4-0ubuntu2` (Plasma
  **6.6** line, Qt 6.10.2, KF6 6.24-generation) and `sddm` 0.21.x;
  `kubuntu-desktop` (1.496) depends on `plasma-workspace`,
  `plasma-session-wayland`, `kwin-wayland`, `sddm`, `plasma-integration`,
  `polkit-kde-agent-1`, `xdg-desktop-portal-kde`, and recommends `konsole`,
  `kate`, `dolphin`, `kde-spectacle`, `systemsettings`.
- `plasma-session-wayland` installs `/usr/share/wayland-sessions/plasma.desktop`
  — the distro session entry; no custom entry is published. `qdbus-qt6`
  (6.10.2-1, universe; a hard dependency of `plasma-workspace`) ships
  `/usr/bin/qdbus6` and `/usr/lib/qt6/bin/qdbus` — **not** `qdbus` on PATH
  (`/usr/bin/qdbus` exists only via the deprecated Qt5-era `qtchooser`),
  which is why the repository ships a user-local `qdbus` → `qdbus6` wrapper
  for plasma-manager's generated scripts.
- `plasma-workspace` ships `/usr/bin/plasma-apply-{colorscheme,cursortheme,desktoptheme,lookandfeel}`
  and `/usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons` — the exact
  distro commands the generated startup scripts and the declarative icon
  theme use. `libkscreenlocker6` owns `/usr/lib/pam.d/kde`; **no Resolute
  package ships `/etc/pam.d/kde`**, so the retired repository file shadows
  the distro lock-screen PAM service and the migration removes it.
- Pinned plasma-manager (`a19a2a02`) semantics were verified from its
  source, not assumed: `programs.konsole.enable` writes only `konsolerc`,
  profiles and color schemes (no package); `programs.kate.enable` installs
  `cfg.package` (default `pkgs.kdePackages.kate`) unless
  `programs.kate.package = null`; the `panels` module automatically adds
  Nix widget packages (`kara`, `plasma-panel-colorizer`, `plasmusic-toolbar`)
  to `home.packages` for known applet IDs, which the flake overlay
  neutralizes; `workspace.iconTheme` generates a startup script calling the
  **Nix** `plasma-workspace`'s `plasma-changeicons` by store path, replaced
  by the declarative `kdeglobals` key plus the distro helper; and the
  generated startup children are `#!/bin/sh` scripts using the Bash-only
  `trap … ERR`, so the pinned-Bash autostart runner remains required and is
  covered by the regression test.
- KWin **6.6** window-rule semantics were verified from the `v6.6.0` tag:
  `PlacementPolicy` in `src/options.h` orders `PlacementCentered` = **5**
  (identical to 6.8), `rulesettings.kcfg` stores it numerically with
  `placementrule` force = 2, substring match = 2. The Wofi rule value is
  unchanged; the comment now cites the 6.6 enum.
- Extension composition was verified by inspecting the pinned sources:
  Kröhnkite 0.9.9.2 is a `declarativescript` KWin package (pure QML/JS, no
  native library); Window Title Fork (`bd470d2f`) is pure QML; PlasMusic
  Toolbar 4.3.1 is a `stdenvNoCC` data copy. **Kara and Panel Colorizer
  contain native C++ QML plugins.** As of 2026-12 their routes differ:
  Kara is a Kubuntu-native Debian package (the record section below), and
  only Panel Colorizer remains Nix-managed — by the repository owner's
  decision (no Kubuntu package exists upstream), installed through
  plasma-manager's panel module, discovered via the generic-Linux
  `XDG_DATA_DIRS` (profile share), with its compiled QML module resolved
  through the Home Manager-managed
  `~/.config/plasma-workspace/env/nix-native-extensions.sh` script. That
  mechanism is verified from source on both sides: Plasma 6.6's
  `startplasma.cpp` `runEnvironmentScripts()` sources
  `plasma-workspace/env/*.sh`. The script only **appends** the profile's
  `lib/qt-6/qml` (now containing only `org/kde/plasma/panelcolorizer` — a
  unique import name that cannot shadow distro modules) to
  `QML_IMPORT_PATH`/`QML2_IMPORT_PATH`. The trade-off is explicit and
  live-gated: Panel Colorizer is compiled against the Nix Plasma 6.8/Qt
  6.12 stack while the distro shell runs Plasma 6.6/Qt 6.10, so loading it
  on the real host is a mandatory verification step (missing-symbol
  failures are possible and documented as such). Kara needs no session
  wiring at all anymore: its plasmoid and compiled module are dpkg-owned
  under `/usr/share/plasma/plasmoids` and `/usr/lib/<triplet>/qt6/qml`.
- The Kara native-package rework (2026-12) is verified at the packaging and
  archive level, and its record follows in
  [the Kara native package record](#the-kara-native-package-record-2026-12)
  below.
- `home.stateVersion` is `"26.11"` (in the pinned Home Manager's enum) — an
  explicit, user-directed migration from `25.11`, checked against the
  pinned Home Manager's own `rl-2611.md` state-version delta (Darwin
  Firefox `configPath`, notmuch defaults, zellij KDL escaping,
  `programs.claude-code.configDir`): none of those options is used by this
  configuration, and the Linux Firefox `configPath` is pinned explicitly in
  `home/research.nix`.
- `flake.lock` history: the original rebase removed the `kara-source` input
  with the first Nix-no-build decision, re-added it **pinned by revision**
  (`github:dhruv8sh/kara/64a843c…`) when the owner chose to manage Kara and
  Panel Colorizer from Nix, and removed it again with the 2026-12
  Kubuntu-native Kara package (the second removal deleted only the
  `kara-source` node and its root reference; every other locked revision
  and hash stayed byte-for-byte identical, and `home.stateVersion` is
  untouched). The locked narHash of the retired input was
  `sha256-UZ3D4FtDuF4wT2EmnbioyHu19wVNYl0mQNZly5b4Mik=`.
- `targets.genericLinux.gpu` is disabled: the distro owns Mesa/GL, and the
  module's activation would otherwise advertise a `/run/opengl-driver`
  setup built from Nix. Consequence to verify live: Nix applications that
  require direct GL (Firefox WebGL) must be exercised on Kubuntu; if broken,
  the options are the distro Firefox or a separately reviewed nixGL decision.

### Current native test boundary

`scripts/check` runs the full static suite plus `nix flake check`, which
builds all three Home Manager activation packages and the two sandboxed
generation checks (`home-config`, `desktop-assets`). They verify the built
outputs, not a live desktop: no Nix KDE application, session or portal
runtime in the profile beyond the one sanctioned Nix-managed extension
(Panel Colorizer), **no Kara plasmoid or QML module in the profile while
the generated panel layout keeps the `org.dhruv8sh.kara` applet ID**,
distro-only commands in the generated startup scripts, extension metadata
and applet IDs, native-plugin exclusion from the data-only extensions plus
linkage resolution of the sanctioned native, the wallpaper decode, the
hotkey desktop entry, KConfig writer idempotence with exact
`kwinrc`/`kwinrulesrc`/`kglobalshortcutsrc`/`kdeglobals`/`konsolerc`/`katerc`
content, and the Bash autostart retry semantics. `scripts/check` also lints
and syntax-checks `scripts/build-kara-deb`, but **it does not compile the
native Kara package** — that gate runs only on Kubuntu 26.04 via
`scripts/build-kara-deb`. `scripts/test-deployment.py` stub-verifies the
apply order (preflight → Ansible → build → activate → postflight), every
fail-fast path, `--check` isolation and the lock pins; the apply sequence
itself is unchanged. `scripts/check-kubuntu` is the read-only on-host
runtime checker: its preflight now requires the installed native Kara
package at the exact version from `packaging/kara/source.env`, and its
postflight additionally requires dpkg-owned Kara files under `/usr`,
sanitized `ldd` resolution without `not found` or `/nix/store` entries,
`kpackagetool6` discovery from the system path, the absence of Kara from
the Nix profile and `~/.local/share`, and fails on a stale upstream
`plasma-workspace/env/kara.sh` with a manual-cleanup instruction.

Not verified here and never claimed: the real Kubuntu installer, the
native Kara build itself (it needs the Resolute toolchain; the planning
host is NixOS and no generic CI runner may claim it), a live
SDDM→Plasma login, portals/file dialogs, session environment propagation
through SDDM's `wayland-session` profile sourcing, extension loading in a
6.6 session (including Kröhnkite tiling and the Kara/Panel Colorizer live
gates), the camera transaction and OEM boot on `laptop-xps`,
`iio-sensor-proxy` behavior on the 2-in-1, and NVIDIA compute on the
workstation. These run on the target hosts/VMs following
`docs/kubuntu-migration.md`; `docs/validation.md` records their outcomes
only after they are actually executed.

## The Kara native package record (2026-12)

Kara moved from the Nix route to a Kubuntu-native Debian package. Verified
facts behind the packaging — each checked directly, not assumed:

- **Source pin.** Upstream revision
  `cde610dbb70cfc5d08ed0405b9ab2b01ce4aad13` (2026-03-19, "Refinements to
  how the env script is generated") is the revision immediately preceding
  the Plasma 6.7 per-screen desktop API changes in `eb7205f5` and the
  Plasma 6.8 X11-task removal present in the previous `64a843c8` pin. Its
  X11/Wayland runtime split uses the public `taskmanager/` and
  `KWindowSystem`/`KX11Extras` APIs shipped in Resolute's
  `plasma-workspace-dev` (`/usr/include/taskmanager/` includes
  `xwindowtasksmodel.h`, `waylandtasksmodel.h`, `taskfilterproxymodel.h`,
  `activityinfo.h`, `virtualdesktopinfo.h`) — no private headers are
  included by `plugin/*.cpp`. Source inspection is not build proof: the
  Kubuntu 26.04 build remains the hard gate and has **not** been run yet.
- **Orig archive.**
  `git archive --format=tar.gz --prefix=kara-1.0.0+git20260319.cde610/`
  at the pinned commit is byte-deterministic on the same git version
  (verified twice, git 2.56.0 on the planning host); its SHA-256
  `85ba07b8853c09ade6b7dc48d0a16159a01ac55eb4bacc097b382a989a63269f` is
  recorded in `packaging/kara/source.env` and verified by every build. A
  codeload archive was not used: its top-level directory name does not
  match the required `kara-<upstream-version>/`.
- **Version.** Debian version `1.0.0+git20260319.cde610-1` identifies the
  revision (date 2026-03-19 from the commit, short SHA `cde610`); upstream
  `package/metadata.json` declares version 1.0.0 and license GPL-3.0+,
  which the Debian copyright file carries as GPL-3.0-or-later.
- **Resolute build-dependency chain, checked against the archive.**
  `libplasma-dev` (6.6.4-0ubuntu1) depends on `plasma-desktoptheme`
  (the Plasma 6.6 package that now owns the `org.kde.plasma.*` Qt6 QML
  modules), `libkirigami-dev` (which depends on
  `qml6-module-org-kde-kirigami`) and `qt6-declarative-dev` (which depends
  on `qml6-module-qtquick{,-controls,-layouts}`);
  `libplasmaactivities-dev` depends on `qml6-module-org-kde-activities`;
  `libkf6config-dev` (via `libplasma-dev`) depends on
  `qml6-module-org-kde-config`; `kwin-dev` depends on `libkwin6` and
  ships the `KWinConfig.cmake` that exports `KWin::kwin` plus its own
  `FindLibdrm.cmake` (why `libdrm-dev` and `pkg-config` are declared);
  `plasma-workspace-dev` (4:6.6.4-0ubuntu2) supplies the `LibTaskManager`
  CMake config, the public `taskmanager` headers and depends on
  `libtaskmanager6`. **Correction of an earlier record:** Resolute has no
  `libkf6taskmanager-dev` package — LibTaskManager comes through
  `plasma-workspace-dev`, and the runbook reference to the former was
  invalid.
- **QML runtime modules owned by (verified with the archive's package
  contents):** `org.kde.plasma.{components,configuration,core,plasmoid}`
  → `plasma-desktoptheme`; `org.kde.plasma.plasma5support` →
  `qml6-module-org-kde-plasma-plasma5support`; `org.kde.taskmanager` →
  `plasma-workspace` itself (**no `qml6-module-org-kde-taskmanager`
  package exists — it must not be invented**); `org.kde.kcmutils` →
  `qml6-module-org-kde-kcmutils`; `org.kde.kquickcontrols` →
  `qml6-module-org-kde-kquickcontrols`; `org.kde.kirigami` →
  `qml6-module-org-kde-kirigami`; `org.kde.activities` →
  `qml6-module-org-kde-activities`; `org.kde.config` →
  `qml6-module-org-kde-config`. The latter four plus the plasma5support
  module and `plasma-workspace` are explicit Build-Depends because nothing
  in the dev chain installs them by itself.
- **`dh-sequence-qmldeps`** is `Provides:` of Resolute's
  `pkg-kde-tools 0.19.1ubuntu2`; its `dh_qmldeps` inserts before
  `dh_gencontrol` and resolves QML imports via `qmlimportscanner` plus
  `dpkg-query` over installed module `qmldir`s. Two behaviors were read
  from the 0.19.1 source (and cross-checked against 0.22.2): the scanner's
  automatic detection finds only the *built* QML module and would silently
  skip the plasmoid's QML imports, so `debian/kara.qmlfiles` points it at
  both the built module (`-rootPath`) and the packaged plasmoid QML files
  (`-qmlFiles`); and `qmldeps.py` removes the package's own name from the
  generated dependency set (`pkgs -= set([pkg_name, ""])`), so the
  mandatory `debian/qmldeps.overrides` self-mapping
  `org.dhruv8sh.kara kara` resolves Kara's own import without creating a
  self-dependency. Both `debian/qmldeps.overrides` and
  `debian/kara.qmlfiles` hold raw scanner arguments only — their parsers
  split every line into tokens and do not understand `#` comments (a
  comment line would create a bogus `#`-keyed override entry) — so the
  committed files are comment-free and their documentation lives in
  `debian/rules`.
- **Install paths.** ECM's `KDEInstallDirs` with `/usr` on multiarch
  selects `lib/x86_64-linux-gnu` and `lib/x86_64-linux-gnu/qt6/qml` — the
  same paths the Resolute plasma packages themselves use — so the package
  ships the plasmoid under `/usr/share/plasma/plasmoids/org.dhruv8sh.kara`
  (via `plasma_install_package`), the backing `libkara.so.*` in the
  multiarch libdir, and `libkaraplugin.so` + `qmldir` + `kara.qmltypes`
  under the system QML dir. Upstream's user-session environment script is
  deliberately not packaged (`debian/rules` never invokes
  `install.sh`/`dev.sh`).
- **Neutralization.** The pinned plasma-manager's `panels.nix` maps
  `"org.dhruv8sh.kara" = [ kara ]`, so the panel keeps declaring the
  applet while the flake overlay replaces `pkgs.kara` with an empty
  `runCommand` package (the established `plasmusic-toolbar` pattern);
  nothing Kara-related lands in the profile, and no `/nix/store` RUNPATH
  can appear in any loaded Kara binary.

### Kara native-package validation status

Recorded outcomes only; nothing below is claimed from CI:

- **Native build on Kubuntu 26.04:** **not yet run** (the planning host is
  NixOS). `scripts/build-kara-deb` is the gate: a failure means either a
  minimal reviewed patch under `packaging/kara/debian/patches/` or a
  documented blocker — never a distro desktop upgrade or a PPA.
- **Lintian/ELF/Depends inspection:** not yet run; it is part of the same
  script. Known-expected Lintian warning (verified severity from the
  Lintian tag index): the unversioned `libkara.so` name-link in a non-dev
  package (`link-to-shared-library-in-wrong-package`, warning) —
  acceptable for a single local package carrying its own dev symlink per
  the tag's own guidance, and to be resolved or overridden only if the
  report shows more.
- **Live Plasma acceptance (fresh SDDM → Plasma Wayland login, Kara
  rendering/scrolling/dragging, settings, `journalctl --user`, repeated
  after plasmashell restart and per host):** **not yet run**; the
  checklist lives in README.md and the runbook.

## Historical record: the retired Ubuntu-Server/Nix-Plasma architecture

The sections below document the retired architecture and remain as evidence
for the migration runbook's legacy-artifact inventory. They are **not** the
current configuration: `/etc/pam.d/kde`, the SDDM session publication, the
`/run/wrappers/bin/unix_chkpwd` link, `/run/opengl-driver`,
`/etc/netplan/50-network-manager.yaml` and the Nix-built Plasma runtime no
longer exist in the repository, and their leftovers are removed by the
documented migration only.

| Component | Version / revision |
| --- | --- |
| Nixpkgs | `5adc50831c259f87faeb09ddf930d43597197473` |
| Home Manager | `ab97a5d09e0f2aa7339cfd35ec5824fd6653e27c` |
| plasma-manager | `a19a2a029fa180911bd89c554dca1616e10f4c1d` |
| Nix Plasma / KWin (retired) | 6.8.0 |
| Kröhnkite | 0.9.9.2, maintained Codeberg source |
| Kara source (retired Nix route) | upstream `64a843c82cfca7e278727aede3801a04dd95556c` (rev-pinned input) — superseded 2026-12 by the Kubuntu-native package pinned at `cde610dbb70cfc5d08ed0405b9ab2b01ce4aad13` |
| Window Title Fork | harunkrl fork, `bd470d2f8b860b28795f9c8a73aec1b98924c5d0` |
| Panel Colorizer (Nix-managed) | 8.0.0 |
| PlasMusic Toolbar | 4.3.1 |
| Wofi | 1.5.3 |
| Validation Ansible core | 2.21.4 |
| Validation Nix executable | 2.34.8 (stable documentation: 2.34.9) |

Retired-architecture findings that informed the rebase and the migration
procedures:

- Nixpkgs' Kara 1.0.0 failed to compile against Plasma 6.8 because it
  included the removed `taskmanager/xwindowtasksmodel.h`; the pinned
  upstream revision fixed that but targets Plasma 6.8-era APIs. Kara was
  never usable as data: its `plugin/` directory builds a native QML module.
- The original Window Title Plasma 6 port imports a private appmenu module
  removed in Plasma 6.6; the selected fork carries the compatibility fixes,
  which is why it stays pinned for the Kubuntu target.
- Panel Colorizer 8 uses JSON `globalSettings` with `panel.normal` and
  `widgets.normal`; the declared v8 schema is kept in the panel
  configuration for the future Kubuntu-native build.
- Ubuntu 26.04 selects `sudo` through `update-alternatives`: the
  higher-priority `sudo-rs` alternative wins over classic sudo
  (`/usr/bin/sudo.ws`). The pinned Ansible Core 2.21.4 does not reliably
  recognize `sudo-rs`'s password prompt, so the inventory sets
  `ansible_become_exe: /usr/bin/sudo.ws` (unchanged in the rebase; verified
  reasoning, runtime prompting still requires the on-host apply).
- Host-observed SDDM facts from the retired setup that remain relevant:
  Ubuntu's SDDM greeter requires a display server (`/usr/bin/X` from
  `xserver-xorg`) when running its X11 backend; SDDM evaluates `TryExec` as
  the unprivileged `sddm` user, so session entries under private home
  directories must not rely on it. Neither matters for the distro
  `plasma.desktop` entry, which `TryExec`es `/usr/bin/startplasma-wayland`.
- Plasma 6.8's lock-screen prompt-timing race
  ([KDE bug 515299](https://bugs.kde.org/show_bug.cgi?id=515299)) is a
  separate UI issue from PAM configuration; the failure class was observed
  under the Nix session and may reappear independently of the rebase.

## laptop-xps camera and OEM kernel evidence (unchanged by the rebase)

The `laptop-xps` (2024 Dell XPS 13 9350, Core Ultra 200V) Intel IPU7 camera
migration is implemented in the second, host-scoped playbook play, preserved
byte-identically by the rebase. The following upstream facts were verified
directly against the archives and released sources rather than assumed:

- Ubuntu Resolute `main`/`resolute-updates` publishes the OEM kernel series
  the plan names: `linux-oem-26.04` (currently `7.0.0-1019.19`, depending on
  `linux-image-oem-26.04` — which hard-depends on `linux-firmware` — and
  `linux-headers-oem-26.04`) and the signed module metas
  `linux-modules-ipu7-oem-26.04`, `linux-modules-vision-oem-26.04`,
  `linux-modules-usbio-oem-26.04` and
  `linux-modules-v4l2loopback-oem-26.04`, all from `linux-main-signed-oem-7.0`
  at one ABI. Stale `*-oem-24.04*` series still exist in the same archive,
  which is why the candidate guard rejects them explicitly.
- Canonical's Dell archive serves `resolute/somerville`. The Resolute
  `libcamhal-ipu7x` (`0~git202604141000.58e6f01-1~ubuntu26.04.1`) is the IPU7
  Lunar Lake HAL and its `Modalias` is
  `oem(pci:v00008086d0000645Dsv*sd*bc*sc*i*)` — exactly the `8086:645d`
  controller the hardware preflight requires. The same archive also carries
  `libcamhal-ipu75xa` for different silicon (intentionally not used),
  `gstreamer1.0-icamera`, the IPU7 Lunar Lake sensor profiles, and
  `libcamhal-common` with the ipu6/ipu7 udev rules that remove the `uaccess`
  tag from the raw nodes.
- Ubuntu Resolute `universe` publishes `v4l2-relayd` `0.2.0-0ubuntu1`, whose
  `Depends` names `v4l2loopback-dkms`. That name is satisfied **virtually**
  inside the playbook's single transaction:
  `linux-main-modules-v4l2loopback-7.0.0-1019-oem` `Provides:
  v4l2loopback-dkms, v4l2loopback-modules`, so naming the signed OEM loopback
  module package next to `v4l2-relayd` keeps the real DKMS source package
  out; the simulated-transaction guard asserts this on the target host.
- v4l2-relayd 0.2.0 service semantics were read from the released tarball and
  Debian packaging: `v4l2-relayd.service` is a `Type=oneshot`,
  `RemainAfterExit=yes` group lead (`ExecStart=/bin/true`,
  `WantedBy=multi-user.target`); the per-camera `v4l2-relayd@.service`
  template declares `PartOf=v4l2-relayd.service` with hardened device access;
  and `v4l2-relayd-generator` symlinks one instance per
  `/etc/v4l2-relayd.d/*.conf` into `v4l2-relayd.service.wants/`. The package
  postinst documents that relayd configuration historically came from
  `libcamhal-common`. The playbook therefore only *enables* the group lead
  and never starts it or creates units.
- `ubuntu-oem-keyring` (Ubuntu main) installs
  `/usr/share/keyrings/ubuntu-oem-keyring.gpg` referenced by the copied deb822
  stanza; the Dell archive's `resolute` suite and `somerville` component were
  confirmed to exist and to be actively updated.

Design notes grounded in those facts:

- The Dell source is written with `ansible.builtin.copy` instead of
  `deb822_repository`: that module requires `python3-debian`, so a first-run
  `--check` would fail on its unmet prerequisite exactly when the keyring
  install was only simulated. The stanza is static, so a verbatim copy is
  sufficient and dependency-free.
- Package-dependent tasks — apt-cache candidate resolution, the
  `apt-get --simulate` audit, the install, and the relay enablement — are
  gated with `when: not ansible_check_mode` for the same first-run reason: a
  simulated source file and refreshed indexes do not exist during `--check`.
  The guards are the opposite: read-only discovery commands run with
  `check_mode: false` so a dry run cannot skip them, and every guard
  assertion still applies.
- The TPM-FDE guard traces the root device chain (`findmnt`/`lsblk -s`,
  LVM-on-LUKS included) and inspects the LUKS enrollment only for an
  encrypted root: `cryptsetup luksDump` when `cryptsetup-bin` is installed,
  otherwise `systemd-cryptenroll <device>`, which — invoked without an
  operation, verified in the systemd source — only lists slot types and never
  modifies the volume. A `systemd-tpm2` token or a `tpm2`/`tpm2-fido2` slot
  fails the apply referencing
  [LP #2175824](https://bugs.launchpad.net/canonical-kernel-snaps/+bug/2175824);
  an unencrypted root, passphrase-only LUKS, or a TPM that is merely present
  are all allowed. The luksDump token search is the primary detection and
  covers every systemd TPM2 variant; the cryptenroll table pattern only
  matches that tool's slot-type cells.
- The transaction audit is convergence-aware: on a second apply every camera
  package is already installed at its candidate version, so the simulated
  transaction is a no-op with no `Inst` lines. The signed-OEM-v4l2loopback
  requirement therefore only applies when the simulation installs something,
  which keeps the audit green on the `changed=0` re-run the plan requires.
  The stale-Noble candidate rejection is a deliberate version-string
  heuristic (`24.04` in the candidate version — Dell Noble builds carry
  `~ubuntu24.04.N`), not a source check; the ABI coherence and transaction
  audits provide the second layer.

### Camera static coverage and its boundary

`scripts/check-static` parses `ansible-playbook --list-tasks --limit
<host>` per play section: each named camera task must be listed exactly once
and only inside the play whose pattern is `laptop-xps`, and the limit-aware
`--list-hosts` output must show that play matching exactly one host for
`--limit laptop-xps` and zero hosts for the other two hosts. It also asserts
that none of the retired Nix-Plasma task names reappears in the playbook.
Plain `--list-tasks` alone cannot provide the reject direction — it lists
every play regardless of `--limit` — which is why the camera tasks live in
their own host-scoped play in the first place.

CI and the development host can validate none of the following, and no such
claim is made: the real `8086:645d` hardware and its sensor/media graph, the
target machine's actual TPM/LUKS state, the real apt transaction against
Canonical's servers, the OEM boot, suspend/resume, or a single frame of
video capture. These must be exercised on `laptop-xps` following the
runbook's apply, reboot and camera verification steps. The pre-flight
guards are fail-closed by construction, but passing guards are not camera
certification.

## Home Manager correctness audit (rebase)

All modules under `home/`, the flake composition, the generated activation
code, KConfig output and the autostart scripts were reviewed against the
pinned Home Manager/plasma-manager sources, and the pinned modules' actual
behavior (packages added, commands generated) was inspected in the store
rather than assumed. Evaluation reports no Home Manager warnings. The host
modules intentionally contain only verified hardware comments; all three
currently share the same user configuration.

Audit outcomes specific to the rebase:

- The generated startup scripts contain no `/nix/store` executable
  references; the only Nix interpreter is the pinned Bash inside the
  autostart runner, which is required because the pinned plasma-manager
  still generates `/bin/sh` children with `trap … ERR` (regression-tested).
- The `qdbus` wrapper exists because plasma-manager's generated scripts
  call the historical command name while Kubuntu ships `qdbus6`; the
  wrapper is confined to the autostart context by the runner's `PATH`
  prepend and does not alter the global session environment.
- The Bash startup policy (`home.file.<path>.force` replacing
  `~/.bashrc`, `~/.profile`, `~/.bash_profile` without backups) is
  unchanged; the previously documented upstream edge cases still apply.

System-level integrations are outside Home Manager's scope and are now
Kubuntu's territory; the repository only verifies them. No native KDE
privileged helper from Nix is installed or certified.

Ansible lint passes its production profile; its pinned dependencies emit
Python and Ansible API deprecation notices. These are tool dependency
notices, not playbook lint failures.

## Sources checked

- [Kubuntu 26.04](https://kubuntu.org/) and the Resolute archive:
  [plasma-workspace](https://packages.ubuntu.com/resolute/plasma-workspace),
  [plasma-session-wayland](https://packages.ubuntu.com/resolute/plasma-session-wayland),
  [sddm](https://packages.ubuntu.com/resolute/sddm),
  [qdbus-qt6](https://packages.ubuntu.com/resolute/qdbus-qt6),
  [kubuntu-desktop](https://packages.ubuntu.com/resolute/kubuntu-desktop),
  [libkscreenlocker6](https://packages.ubuntu.com/resolute/libkscreenlocker6)
- [KWin v6.6.0 `src/options.h` and `src/rulesettings.kcfg`](https://invent.kde.org/plasma/kwin/-/blob/v6.6.0/src/options.h)
  (PlacementPolicy order, placement/placementrule storage)
- [plasma-manager](https://github.com/nix-community/plasma-manager), plus
  the pinned module implementations (`konsole.nix`, `kate/default.nix`,
  `panels.nix`, `workspace.nix`, `startup.nix`, `hotkeys.nix`,
  `write_config.py`)
- [Kröhnkite](https://codeberg.org/anametologin/Krohnkite) and its pinned
  0.9.9.2 package output (declarativescript, no native code)
- [Kara](https://github.com/dhruv8sh/kara) (native plugin inspection at
  `cde610dbb70cfc5d08ed0405b9ab2b01ce4aad13`, the new Kubuntu-native
  package pin) and [Panel Colorizer](https://github.com/luisbocanegra/plasma-panel-colorizer)
  (CMake build inspection) — the one remaining Nix-managed native extension
- [pkg-kde-tools](https://salsa.debian.org/qt-kde-team/pkg-kde-tools)
  (`dh_qmldeps`/`qmldeps.py` 0.19.1ubuntu2 source, the Resolute version,
  cross-checked against 0.22.2) and the
  [dh_qmldeps usage documentation](https://qt-kde-team.pages.debian.net/dh_qmldeps.html)
- Ubuntu Resolute package pages and contents used for the Kara packaging:
  [libplasma-dev](https://packages.ubuntu.com/resolute/libplasma-dev),
  [plasma-desktoptheme](https://packages.ubuntu.com/resolute/plasma-desktoptheme),
  [plasma-workspace-dev](https://packages.ubuntu.com/resolute/plasma-workspace-dev),
  [kwin-dev](https://packages.ubuntu.com/resolute/kwin-dev),
  [qt6-declarative-dev](https://packages.ubuntu.com/resolute/qt6-declarative-dev),
  [pkg-kde-tools](https://packages.ubuntu.com/resolute/pkg-kde-tools) and
  the archive contents search that resolved every QML module owner
  (notably `plasma-workspace` shipping `org.kde.taskmanager`)
- [Lintian tag: link-to-shared-library-in-wrong-package](https://lintian.debian.org/tags/link-to-shared-library-in-wrong-package.html)
  (severity and the small-package guidance used for the expected warning)
- [PlasMusic Toolbar](https://github.com/ccatterina/plasmusic-toolbar) and
  its stdenvNoCC nixpkgs packaging
- [Window Title Plasma 6.6+ fork](https://github.com/harunkrl/plasma6-window-title-applet)
- [Home Manager non-NixOS integration](https://nix-community.github.io/home-manager/)
  and the pinned `targets/generic-linux` implementation
- Official [Dracula GTK/KDE](https://github.com/dracula/gtk) and
  [Konsole](https://github.com/dracula/konsole) sources
- [Ubuntu 26.04 releases](https://releases.ubuntu.com/26.04/)
- [Ubuntu Resolute archive](https://archive.ubuntu.com/ubuntu/dists/resolute/)
- [Ubuntu system utility replacements: sudo-rs](https://ubuntu.com/server/docs/reference/other-tools/sudo-rs)
- [Nix flake update](https://nix.dev/manual/nix/stable/command-ref/new-cli/nix3-flake-update.html)
- [SDDM configuration reference](https://github.com/sddm/sddm/blob/develop/data/man/sddm.conf.rst.in)
  and [session model filtering](https://github.com/sddm/sddm/blob/develop/src/greeter/SessionModel.cpp)
- [freedesktop Desktop Entry specification: recognized keys](https://specifications.freedesktop.org/desktop-entry-spec/latest/recognized-keys.html)
- [Dell OEM vendor archive](http://dell.archive.canonical.com/) (`resolute/somerville`)
- [v4l2-relayd upstream and 0.2.0 packaging](https://launchpad.net/v4l2-relayd)
- [LP #2175824: TPM FDE missing components for Intel MIPI camera](https://bugs.launchpad.net/canonical-kernel-snaps/+bug/2175824)
- [systemd-cryptenroll](https://www.freedesktop.org/software/systemd/man/latest/systemd-cryptenroll.html)
- [KDE bug 515299: prompt submissions dropped when authentication starts too soon](https://bugs.kde.org/show_bug.cgi?id=515299)
