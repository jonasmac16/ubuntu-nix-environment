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
  Toolbar 4.3.1 is a `stdenvNoCC` data copy; **Nokara (`bf0d003`) is pure
  QML/JavaScript with a kcfg configuration schema and no native library;
  and Panel Colorizer 8.0.0 is a CMake build against `plasma-desktop` plus
  a self-contained Nix-wrapped Python helper.** No Kubuntu package exists
  for Panel Colorizer, so the repository owner decided to install and
  manage it from Nix: plasma-manager's panel module installs the widget
  package into the profile, distro plasmashell discovers the applet
  through the generic-Linux `XDG_DATA_DIRS` (profile share), and the
  compiled QML module resolves through a Home Manager-managed
  `~/.config/plasma-workspace/env/nix-native-extensions.sh` script. That
  mechanism is verified from source on both sides: Plasma 6.6's
  `startplasma.cpp` `runEnvironmentScripts()` sources
  `plasma-workspace/env/*.sh`. The script only **appends** the profile's
  `lib/qt-6/qml` (containing only `org/kde/plasma/panelcolorizer` — a
  unique import name that cannot shadow distro modules) to
  `QML_IMPORT_PATH`/`QML2_IMPORT_PATH`. The trade-off is explicit and
  live-gated: the plugin is compiled against the Nix Plasma 6.8/Qt 6.12
  stack while the distro shell runs Plasma 6.6/Qt 6.10, so loading it on
  the real host is a mandatory verification step (missing-symbol failures
  are possible and documented as such). Every other native extension must
  still follow the distro-native `.deb` route in the runbook.
- **Nokara replaced the retired Kara applet** in the top panel's left side
  (Kickoff → Nokara → Window Title). Kara's route was a native C++ QML
  plugin installed into the Nix profile together with a second entry in the
  `plasma-workspace/env` QML import path; Nokara needs neither, so the
  profile now carries exactly one Nix-native extension and the env script
  exactly one module. Nokara's applet ID is `com.n3thshan.nokara`, its
  declared minimum Plasma API version is 6.6, and it is installed as
  portable user data at
  `~/.local/share/plasma/plasmoids/com.n3thshan.nokara` by a `stdenvNoCC`
  data copy of the pinned revision's `metadata.json` and `contents/`. Its
  declarative panel configuration (single row, wraparound, filled/open dot
  characters, explicit spacing, Grid View on middle-click) is written
  through plasma-manager's generic `config.General` support and asserted
  in the generated panel script.
- **Three upstream defects in Nokara's settings dialog** were found by
  reading the pinned `contents/ui/configGeneral.qml` and recorded here so a
  live tester does not read them as a regression of this configuration:
  (a) the `radiusSlider` and the `hideSingleWorkspace` check box have no
  `cfg_radiusFactor` / `cfg_hideSingleWorkspace` property aliases, so the
  dialog does not write those two keys back; (b) the active/inactive
  indicator text fields are initialised from `Plasmoid.configuration.activeDot`
  and `Plasmoid.configuration.inactiveDot`, which do not exist in the
  applet's kcfg schema (the schema's keys are `activeText` and
  `inactiveText`), so those two fields can start out empty even though the
  widget itself renders the configured characters. The **runtime** applet
  (`contents/ui/DesktopRepresentation.qml`) reads `activeText` and
  `inactiveText` correctly, so the declared dot characters do take effect
  on the panel. The repository does not patch Nokara's settings UI.
  `radiusFactor` is intentionally left at its upstream default because it
  only sizes the highlight rectangle, which `highlightOnActive = false`
  keeps hidden.
- `home.stateVersion` is `"26.11"` (in the pinned Home Manager's enum) — an
  explicit, user-directed migration from `25.11`, checked against the
  pinned Home Manager's own `rl-2611.md` state-version delta (Darwin
  Firefox `configPath`, notmuch defaults, zellij KDL escaping,
  `programs.claude-code.configDir`): none of those options is used by this
  configuration, and the Linux Firefox `configPath` is pinned explicitly in
  `home/applications/firefox/default.nix`.
- `flake.lock` changed exactly once in the rebase plus two owner-directed
  changes: the `kara-source` input was removed with the first
  Nix-no-build decision, then re-added — pinned by revision
  (`github:dhruv8sh/kara/64a843c…`) — when the owner chose to manage Kara
  and Panel Colorizer from Nix; the locked narHash
  (`sha256-UZ3D4FtDuF4wT2EmnbioyHu19wVNYl0mQNZly5b4Mik=`) was identical to
  the pre-rebase pin. In the Kara → Nokara replacement the `kara-source`
  node was removed and `nokara-source` was added at
  `github:n3thshan/nokara/bf0d003b856bfdb8b43d6767488e794bfbb03c2d`
  (`narHash` `sha256-Yll05cqrmUlBHTurbSi94qkEjQj8tDC9paBRjdLicOE=`); no
  other input was touched, and every other pin is byte-identical throughout.
- `targets.genericLinux.gpu` is disabled: the distro owns Mesa/GL, and the
  module's activation would otherwise advertise a `/run/opengl-driver`
  setup built from Nix. Consequence to verify live: Nix applications that
  require direct GL (Firefox WebGL) must be exercised on Kubuntu; if broken,
  the options are the distro Firefox or a separately reviewed nixGL decision.

### Native focus follows mouse (2026-12-22)

The shared desktop module declares `FocusPolicy=FocusFollowsMouse`,
`DelayFocusInterval=0` and `AutoRaise=false` in `kwinrc` `[Windows]`.
The [KWin 6.6.4 schema](https://github.com/KDE/kwin/blob/v6.6.4/src/kwin.kcfg#L87-L154)
and [pinned plasma-manager writer](https://github.com/nix-community/plasma-manager/blob/a19a2a029fa180911bd89c554dca1616e10f4c1d/script/write_config.py#L106-L139)
were inspected for compatibility. No new script or dependency is required.
The pinned Nixpkgs recipe now specifies Kröhnkite 0.9.11.1; the older
version references below describe the historical validation record.
Automatic pointer centering is deferred (see PLAN.md). Static/build and
live acceptance of this change have not yet been verified. On each desktop
host, after separately authorized activation and fresh login, verify the
three effective keys, hover focus without raising, keyboard navigation,
click/drag/menu/launcher/modal interactions and multi-output behavior.
Record previous effective values before activation for rollback; restoring
a generation alone may retain these keys because overrideConfig is false.

### Current native test boundary

`scripts/check` runs the full static suite plus `nix flake check`, which
evaluates and builds the Home Manager activation package for each host.
Configuration-specific snapshot checks (`workspace-templates`,
`home-config`, `desktop-assets`) are no longer registered as flake checks:
changes to workspace profiles, keybindings, applications, panel widgets
and theme preferences should not require maintaining duplicate expected
values. Home Manager module types, structural assertions, build checks,
formatting, linting and deployment/system-ownership guards remain in force.
The legacy Python generation and asset diagnostics remain available for
manual use against their original configuration; their snapshot expectations
may need updating. Historical results below do not describe active CI checks.
`scripts/test-deployment.py` stub-verifies the apply order (preflight →
Ansible → build → activate → postflight), every fail-fast path, `--check`
isolation and the lock pins. `scripts/check-kubuntu` is the read-only
on-host runtime checker.

The Kara → Nokara replacement was verified by the repository checks
(`scripts/check` passing on the working tree, the built profile carrying
only `luisbocanegra.panel.colorizer` as a Nix-native extension, the built
user data carrying Nokara's complete QML assets and no `.so`, and the
generated panel script containing the Kickoff → Nokara → Window Title order
with all fifteen declared Nokara configuration values). **No live Plasma
session was run**, so Nokara's rendering, desktop switching, Grid View and
settings persistence on Plasma 6.6 remain unverified.

Not verified here and never claimed: the real Kubuntu installer, a live
SDDM→Plasma login, portals/file dialogs, session environment propagation
through SDDM's `wayland-session` profile sourcing, extension loading in a
6.6 session (including Nokara's behaviour and Kröhnkite tiling), the camera
transaction and OEM boot on `laptop-xps`, `iio-sensor-proxy` behavior on
the 2-in-1, and NVIDIA compute on the workstation. These run on the target
hosts/VMs following `docs/kubuntu-migration.md`; `docs/validation.md`
records their outcomes only after they are actually executed.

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
| Kara source (retired; Nix-managed) | upstream `64a843c82cfca7e278727aede3801a04dd95556c` (rev-pinned input, removed 2026-12-03) |
| Nokara source (current; data-only) | upstream `bf0d003b856bfdb8b43d6767488e794bfbb03c2d` (rev-pinned input) |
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
- [Nokara](https://github.com/n3thshan/nokara) (pure QML/JavaScript
  inspection at `bf0d003`) — the current data-only virtual-desktop applet —
  and [Panel Colorizer](https://github.com/luisbocanegra/plasma-panel-colorizer)
  (CMake build inspection) — the one Nix-managed native extension.
- [Kara](https://github.com/dhruv8sh/kara) (historical; native plugin
  inspection at `64a843c8`) — the retired applet Nokara replaced
- [PlasMusic Toolbar](https://github.com/ccatterina/plasmusic-toolbar) and
  its stdenvNoCC nixpkgs packaging
- [Window Title Plasma 6.6+ fork](https://github.com/harunkrl/plasma6-window-title-applet)
- [Home Manager non-NixOS integration](https://nix-community.github.io/home-manager/)
  and the pinned `targets/generic-linux` implementation
- Official [Catppuccin GTK](https://github.com/catppuccin/gtk), [KDE](https://github.com/catppuccin/kde), [Konsole](https://github.com/catppuccin/konsole), [Alacritty](https://github.com/catppuccin/alacritty), and [KSyntaxHighlighting](https://github.com/catppuccin/ksyntaxhighlighting) sources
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


## Catppuccin regression coverage

scripts/check-static runs test-catppuccin-theme.py, test-kde-theme.py and test-browser-theming.py. The KDE test recomputes upstream Git blob IDs for each vendored Catppuccin KDE v0.4.0 file, checks package identifiers, and asserts that the global-theme defaults do not contain panel, workspace, shortcut or autostart configuration. The browser test validates the owner-supplied Stylus export, AMO policy entries, independent FirefoxPWA policy and existing PWA identities. Graphical SDDM, Plasma, browser-profile and PWA acceptance still require a Kubuntu VM or target host; see catppuccin-theming.md.


## Full-apply system-upgrade regression coverage

The deployment regression harness stubs external commands. It covers
preflight → system-upgrade → Ansible → reboot gate → pinned Home Manager
build/activation → postflight ordering, upgrade and Ansible failure
propagation, pending reboot markers before and after both system stages,
home-only/check-mode/skip semantics, wrapper-option rejection, host and
vault argument forwarding, and update-wrapper delegation without duplicate
APT commands. The APT helper harness simulates refresh, simulation and
transaction failures and asserts that the command line never requests
removal, full-upgrade, autoremove, forced confirmation or automatic reboot.
No generic regression test executes a real APT transaction.

Repository CI is the source of executed static tests, Nix builds and Ansible
syntax/lint checks. The weekly Kubuntu integration job does not invoke
`scripts/apply`, so it cannot prove the new wrapper sequence. Pending reboot,
live KWin/Rounded Corners compatibility and Plasma session acceptance remain
manual Kubuntu VM/host checks; see the migration runbook. A missing reboot
marker is not evidence that the running graphical session has reloaded
upgraded Qt/KWin libraries.

## KRunner and workspace navigation acceptance

The pinned Sporif script (57a32e26c0389f5f1331a5f5435b7bc143d5b8dc,
GPL-2.0-or-later) is installed as user data under
`~/.local/share/kwin/scripts/desktop-auto-back-and-forth`. A reproducible
patch adds Meta+Z and corrects desktop ten to Meta+0. Plasma 6.6 sources
confirm the previous-desktop signal and KRunner's `--runner` option.
The Plasma Search KCM stores ordered favourites in [Plugins][Favorites],
key plugins. The configured IDs are windows, krunner_services,
baloosearch and krunner_webshortcuts. The owner supplied the Activities ID (org.kde.activities2), now explicitly disabled.
Actual installed plugin inventory and ranking remain live acceptance gates.

Before activation, record package versions with `dpkg-query -W plasma-workspace
kwin-wayland libkf6runner6 libkf6baloo6` (adjust package names if necessary),
inspect runner metadata in /usr/share/krunner/dbusplugins and the distro
kf6/krunner plugin directory, and save the current Home Manager generation
and copies of kwinrc, kglobalshortcutsrc, krunnerrc and baloofilerc.
Use an authorised host only. Apply with `./scripts/apply "$(hostname -s)" --home-only`
after prerequisites are provisioned, log out/in, then run
`./scripts/check-kubuntu`. Test numbered repeat, Meta+Z on nonadjacent
desktops, pager and move-follow history, startup and deleted desktop cases,
positional navigation, all movement aliases, and absence of duplicate keys.
Test Meta+D and Alt+F2, Meta+S followed by general search, centered position,
favourite order and disabled runners. Launch Wofi manually and check styling.
Create a harmless temporary text file with unique filename and content in an
already indexed directory; wait for Baloo to index it and search for both.
Delete the temporary file afterward. Initial indexing can increase CPU and
disk use. Do not change exclusions or purge the index. Repeat apply to check
convergence. CI is not evidence of these live results.

Rollback: activate the saved previous Home Manager generation, disable the
new KWin script, remove its user-data link if still present, and log out/in.
Because overrideConfig=false preserves unmanaged entries, restore the saved
values of the affected keys in the four configuration files (including native
numbered shortcuts, Wofi Meta+D, KRunner launch and file-only actions, Meta+Z,
runner favourites and Baloo settings). Remove newly introduced keys that had
no prior value. Preserve unrelated settings and the index; do not reset Plasma.

Live feedback (2026-12-09): numbered navigation, Meta+Z, edge cases, movement, file-only search, Baloo and Wofi passed owner testing. General launch shortcuts were absent and KWin was incorrectly favourited. Corrected Windows ID from KWin 6.6 kwin-runner-windows.desktop and restored the pre-feature shortcut component group; retest both shortcuts and favourites after activation.


## FirefoxPWA Stylus extension coverage

The browser-theming regression test verifies that the Mozilla-signed Stylus add-on
(`{7a7a4a92-a2a0-41d1-9fd7-1e92480d612d}`) is force-installed by the FirefoxPWA
runtime policy from the official AMO `styl-us/latest.xpi` endpoint. It also checks
the identifiers, force-install modes and AMO URLs for Dark Reader, uBlock Origin,
Bitwarden and Tridactyl, and checks all six configured PWA names, URLs and ULIDs.

The test pins the existing `home/applications/firefox/stylus/import.json` Git blob
hash and validates its 136 Catppuccin styles. This guards against accidental
rewrites or a second copy of the export.

Stylus styles are imported manually through Stylus Manager in each browser
environment. Firefox and FirefoxPWA do not share extension storage. CI verifies
the declarative policy and checked-in asset only; it does not verify that Stylus
has loaded or that the 136 styles have been imported into a live FirefoxPWA
profile. That acceptance requires a disposable Kubuntu environment and is
recorded separately from CI.


The FirefoxPWA distribution policy also locks
`firefoxpwa.openOutOfScopeInDefaultBrowser=true` and the
`firefoxpwa.allowedDomains` value to
`accounts.google.com,login.microsoftonline.com`. FirefoxPWA's runtime treats
the latter as a comma-separated host allow-list: these identity-provider
redirects remain in the PWA browser, while other out-of-scope HTTP(S)
navigation opens in the system default browser. Static regression coverage
asserts both values and their managed/locked status.

## Desktop immediate-paste implementation record (2026-12-22)

The feature branch `feat/desktop-auto-paste` vendors
`vasi/kde-auto-paste` at revision
`0bab93dfe231b79fb53ad913020de76e00473112` under its BSD-2-Clause license.
The repository-owned `FocusGuard` snapshots the non-picker window when the
picker activates. Selection is permitted only for that same KWin internal ID;
missing provenance or failure to regain stable focus within five seconds
cancels the paste. Shift+Insert, portal approval, persistent restore-token
support, the KWin focus script and Emojier close script are retained. The Home
Manager unit is Wayland-conditioned, bound to the graphical session, ordered
after Plasma Wayland/KWin services, and has bounded restart handling. The
source package build runs an import check with the service Python environment
and unit tests for the focus guard.

The pinned Vicinae settings request `escape_key_behavior=close_window` and
`close_on_focus_loss=true`. The pinned configuration says focus-loss closing
is ineffective with exclusive layer-shell keyboard interactivity, so the
launcher uses `on_demand`. This has not been live-tested on Kubuntu.

**Credential paste remains blocked as a verified privacy outcome.** The
pinned Bitwarden extension calls `Clipboard.paste(value)`. Vicinae creates a
temporary clipboard offer and schedules restoration; the sensitive-copy
patch does not alter this path or mark that temporary offer concealed. No
Bitwarden extension preference for default paste ordering was found. No such
preference is invented and no credential paste path is redirected through
kde-auto-paste. The explicit native Paste actions remain available, but
credential clipboard-history privacy is NOT VERIFIED and remains a blocker.

### Implementation and verification checklist

| Step | Status | Evidence |
| --- | --- | --- |
| Pinned helper source and license | VERIFIED (source inspection) | Vendored revision and BSD-2-Clause license recorded in `home/desktop/kde-auto-paste`. |
| Destination-window guard | IMPLEMENTED — UNVERIFIED | Pure Python guard snapshots the pre-picker target and fails closed; five focused unit tests passed in a temporary local validation copy; the package-build invocation itself remains unrun. |
| Python/GLib runtime and portal compatibility | BLOCKED | Pinned Nixpkgs exposes `dbus-python` and `pygobject3`; package build includes the exact-interpreter import check. A temporary local validation copy passed five FocusGuard unit tests and py_compile; no local Nix build or live Wayland/portal session was available. |
| Declarative KDE service | IMPLEMENTED — UNVERIFIED | Home Manager unit is imported only by the shared desktop module; Wayland condition, Plasma ordering, graphical-session lifecycle and restart limit are declared. |
| Vicinae Escape/focus-loss behavior | IMPLEMENTED — UNVERIFIED | Pinned settings keys verified in upstream config docs; `on_demand` is set because upstream documents it as required for focus-loss closing with layer-shell. No live session test. |
| Vicinae credential paste privacy | BLOCKED | Native paste offer is not concealed by the existing sensitive-copy patch; clipboard-history behavior requires a privacy-preserving upstream correction or live evidence before this portion can be certified. |
| Documentation | IMPLEMENTED — UNVERIFIED | README and this validation record updated with behavior, diagnostics and rollback. |
| Formatting, package build, Nix evaluation and repository checks | FAILED | GitHub Actions Native validation #615 ran `bash scripts/check` in `Lint and build every host`; the step failed. Detailed logs were not available through the connector, so the specific cause is undetermined. `nix fmt -- --ci` and `git diff --check` were not separately run. |
| Live acceptance on all three desktop hosts | BLOCKED | Deployment is not authorized by the feature plan; no session tests performed. |
| bmrc-hpc exclusion | VERIFIED (composition inspection) | `bmrc-hpc` uses its separate Home Manager composition and does not import `home/desktop/default.nix`. |

### Required local verification

From a clone of this branch, run:

```sh
nix fmt -- --ci
git diff --check
./scripts/check
```

The `kde-auto-paste` package build performs these focused checks in its
isolated interpreter environment:

- `python -c 'import dbus; from gi.events import GLibEventLoop; from gi.repository import GLib, GLibUnix'`
- `python -m unittest discover -s home/desktop/kde-auto-paste/tests -v`
- `python -m py_compile home/desktop/kde-auto-paste/auto_paste.py home/desktop/kde-auto-paste/support/*.py`

Executed locally against a temporary validation copy of the authored guard
and tests:

```sh
python3 -m unittest discover -s /tmp/desktop-auto-paste-check/home/desktop/kde-auto-paste/tests -v
python3 -m py_compile /tmp/desktop-auto-paste-check/home/desktop/kde-auto-paste/support/focus_guard.py /tmp/desktop-auto-paste-check/home/desktop/kde-auto-paste/tests/test_focus_guard.py
```

All five unit tests passed and the syntax check passed. The package derivation,
service interpreter imports and full helper syntax checks have not been run.

After separately authorized deployment, test picker cancellation, first-use
portal approval and denial, repeated selections, rapid focus changes, lock and
unlock, target closure, Kate/Firefox/Konsole, mixed-scale outputs and
touchscreen selection. For Vicinae, test Escape, focus loss and its rbw
unlock/pinentry flow using disposable credentials. Inspect clipboard history
and logs; never use a real vault secret. Test on all three desktop hosts.
No live test is claimed from static inspection or the isolated unit tests.


### CI run status

- Native validation workflow run [#615](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/51127423117), commit `8dd07af1418242c115411c61b8ec26f6b7a73a99`: overall check job FAILED because `Lint and build every host` (which runs `bash scripts/check`) failed. The GitHub connector returned the job conclusion but not the underlying log. Do not infer the specific failure cause.
- The Kubuntu integration settings-resolution job passed.
- The separate `Apply Ansible on the configured LTS environment` job was still provisioning its disposable GitHub-hosted Ubuntu VM at last inspection. Its Ansible run is CI against a throwaway runner, not deployment to the owner's workstation. Its final result was not yet available when this record was updated.
- No production host was touched. No merge or pull request was created.

### Krohnkite minimum-size workaround

The shared Plasma configuration adds a final KWin Window Rule with no
window-class constraint (KWin's default match is Unimportant), window types
`normal`, and `minsize=1,1` with `minsizerule=2` (Force). This is the
declarative equivalent of Krohnkite's documented global minimum-geometry
workaround, using the owner-requested non-zero 1 × 1 size. The pinned
plasma-manager rule serializer emits the KWin `kwinrulesrc` entry; the
upstream KWin schema defines `minsize` as a QSize and `minsizerule` as its
rule mode.

Sources:
- [Krohnkite README — Setting Minimum Geometry Size](https://github.com/esjeon/krohnkite/blob/master/README.md)
- [Pinned plasma-manager window-rules module](https://github.com/nix-community/plasma-manager/blob/a19a2a029fa180911bd89c554dca1616e10f4c1d/modules/window-rules.nix)
- [KWin rulesettings.kcfg](https://github.com/KDE/kwin/blob/b7ae169f16711eaee47f8b644d6ace004fd2803d/src/rulesettings.kcfg)

Status: IMPLEMENTED — UNVERIFIED. Nix evaluation and generated `kwinrulesrc`
inspection have not yet been rerun. Live Krohnkite tile/resize behavior remains
part of Kubuntu host acceptance.
