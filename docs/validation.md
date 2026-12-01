# Validation and compatibility record

Reviewed 2026-12-01. Exact source revisions and hashes live in `flake.lock`.
The target remains Ubuntu 26.04 LTS (current installer: 26.04.1), with latest
compatible packages from the refreshed `nixpkgs-unstable` branch.

## Resolved versions

| Component | Version / revision |
| --- | --- |
| Nixpkgs | `5adc50831c259f87faeb09ddf930d43597197473` |
| Home Manager | `ab97a5d09e0f2aa7339cfd35ec5824fd6653e27c` |
| plasma-manager | `a19a2a029fa180911bd89c554dca1616e10f4c1d` |
| Plasma / KWin | 6.8.0 |
| Qt | 6.12.0 |
| Kröhnkite | 0.9.9.2, maintained Codeberg source |
| Kara | upstream `64a843c82cfca7e278727aede3801a04dd95556c` |
| Window Title Fork | harunkrl fork, `bd470d2f8b860b28795f9c8a73aec1b98924c5d0` |
| Panel Colorizer | 8.0.0 |
| PlasMusic Toolbar | 4.3.1 |
| Wofi | 1.5.3 |
| Nix linux-pam | 1.7.2 |
| Validation Ansible core | 2.21.4 |
| Validation Nix executable | 2.34.8 (stable documentation: 2.34.9) |

The Ubuntu Resolute amd64 main/universe package indexes were checked directly:
all packages named by the playbook exist. The base SDDM package is
`0.21.0+git20250502.4fe234b-2ubuntu3`; updates/security pockets can supply newer
revisions on the target. Apt package resolution/installation has not been run
in an Ubuntu environment during development.

## Compatibility corrections discovered during implementation

- Nixpkgs' Kara 1.0.0 fails to compile against Plasma 6.8 because it includes the
  removed `taskmanager/xwindowtasksmodel.h`. The pinned upstream revision removes
  that API and includes current virtual-desktop support. The override applies to
  both the assembled desktop and plasma-manager's automatic widget dependency.
- The original Window Title Plasma 6 port imports a private appmenu module
  removed in Plasma 6.6. The selected fork contains explicit compatibility fixes.
- Panel Colorizer 8 uses JSON `globalSettings` with `panel.normal` and
  `widgets.normal`. Its installed XML, defaults and UI code were inspected;
  plasma-manager's older high-level colorizer settings are not used.
- Runtime widget testing found a missing `org.kde.draganddrop` QML import.
  Including KDE's declarative/framework integration in the desktop closure fixes it.
- User systemd units and D-Bus activation files are installed through standard
  Home Manager paths, rather than depending solely on late session environment changes.
- Ubuntu 26.04 selects `sudo` through `update-alternatives`: the higher-priority
  `sudo-rs` alternative (`/usr/lib/cargo/bin/sudo`) wins over classic sudo
  (`/usr/bin/sudo.ws`). The pinned validation Ansible core 2.21.4 does not
  reliably recognize `sudo-rs`'s password prompt, because `sudo-rs` nests the
  `-p` text and lets PAM print its own `Password:`, so password-based become
  fails with `Timed out waiting for become success or become password prompt`
  instead of an authentication error. The inventory now sets
  `ansible_become_exe: /usr/bin/sudo.ws` so Ansible alone uses classic sudo;
  the system-wide alternative, interactive prompting and the lockfile stay
  unchanged, without `NOPASSWD` or raised timeouts. Static and inventory
  checks (`ansible-playbook --syntax-check`, `ansible-lint`, `--list-hosts`,
  `ansible-inventory`) never authenticate with sudo, so the become path must
  be verified on the target host with the README's `--ask-become-pass` command
  and apply runs; that runtime verification has not been executed during
  development.
- Host-observed failure, manually confirmed on an actual Ubuntu 26.04 boot
  rather than CI/sandbox-reproduced: Ubuntu's SDDM greeter uses the
  distro-default X11 backend with `X11.ServerPath=/usr/bin/X`, but the
  playbook installed only `xwayland`, which serves the separate purpose of
  running X clients inside the Nix Wayland session and does not satisfy
  SDDM's display-server requirement, so the greeter could not start its
  display server process. The package list now also installs the
  `xserver-xorg` metapackage, which brings in `xserver-xorg-core` providing
  `/usr/bin/X` and `/usr/bin/Xorg` along with the standard input/video driver
  stack.
- Second host-observed failure, likewise manually confirmed: the published
  session entry carried a `TryExec` key pointing at
  `/home/jonas/.nix-profile/bin/start-plasma-workstation`, and SDDM's session
  model evaluates `TryExec` in the pre-login greeter as the unprivileged
  `sddm` user. That user cannot access a path beneath `jonas`'s private home,
  so SDDM filtered out **Plasma (Nix Wayland)** before authentication even
  though the launcher exists. `TryExec` is optional in the freedesktop
  Desktop Entry specification, so the deployed entry now omits it and keeps
  `Exec`; the strengthened pre-task assertion instead requires an existing,
  executable launcher at apply time, and the authenticated `jonas` executes
  it after login. Home-directory permissions were not loosened. Both fixes
  were observed on the affected host only; `scripts/check` and CI never
  start a display manager or probe private-home permissions, so the
  authoritative coverage for both remains the actual SDDM login steps in the
  README, and no additional hosts or full-login coverage are claimed.
- Third host-observed failure, manually confirmed on an actual Ubuntu 26.04
  boot: `/etc/pam.d/kde` pointed Nix libpam at Ubuntu's
  `/usr/lib/x86_64-linux-gnu/security/pam_unix.so` by absolute path, and
  lock-screen authentication failed with a `dlopen` error reporting that the
  module's `libcrypt.so.1` dependency was unavailable inside the Nix Plasma
  process. The short-name/helper fix was confirmed manually on the affected
  host before being made permanent: the pinned nixpkgs supplies linux-pam
  **1.7.2**, whose `pam_unix.so` resolves from
  `/nix/store/<hash>-linux-pam-1.7.2/lib/security/`, links `libcrypt.so.2`, and
  performs the privileged shadow check by executing
  `/run/wrappers/bin/unix_chkpwd` (verified against the built module's
  `NEEDED` entries and strings). `/etc/pam.d/kde` is therefore exactly
  `auth required pam_unix.so` and `account required pam_unix.so`: Nix libpam
  resolves the short module name in its own module directory, and the
  separate Ubuntu helper process — already present as `/usr/sbin/unix_chkpwd`
  (`root:shadow`, mode `2755`, from the `libpam-modules-bin` dependency of the
  installed `libpam-modules`) — performs the shadow check without
  cross-loading Ubuntu's `pam_unix.so` or its `libcrypt.so.1` dependency. This
  is deliberately not a blanket claim that Linux-PAM cannot parse `@include`;
  the flat two-line service simply sidesteps the problematic Ubuntu/Nix
  include chains and unavailable module dependencies that the fuller services
  would pull in. The playbook now validates the helper's ownership and exact
  mode, links `/run/wrappers/bin/unix_chkpwd` to it for the running system, and
  recreates that link through `/etc/tmpfiles.d/nix-pam.conf` after reboots; no
  global PAM service, `/etc/shadow`, or home permissions are changed. Reboot,
  suspend/resume and other hosts were not exercised for this fix: only the
  immediate lock-screen authentication on the affected host was confirmed,
  and the README's apply, idempotence and post-reboot verification steps
  remain the authoritative coverage for the automated tasks.
- Separate from PAM, Plasma 6.8.0 has a prompt-timing UI race: submitting a
  password before the greeter's PAM worker is ready, or during the failure
  delay after a rejected attempt, can drop the response so Enter and the
  unlock button appear to do nothing. Upstream tracks this "authentication
  attempt too soon" class as
  [KDE bug 515299](https://bugs.kde.org/show_bug.cgi?id=515299), whose fix
  series continued into the Plasma 6.8.4 kscreenlocker greeter changes. Wait
  for a fresh prompt and submit the password once; this UI race is
  independent of the helper fix and must not be read as the PAM
  configuration failing again.

## laptop-xps camera and OEM kernel evidence

The `laptop-xps` (2024 Dell XPS 13 9350, Core Ultra 200V) Intel IPU7 camera
migration is implemented in a second, host-scoped playbook play. The
following upstream facts were verified directly against the archives and
released sources rather than assumed:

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

`scripts/check-static` now parses `ansible-playbook --list-tasks --limit
<host>` per play section: each named camera task must be listed exactly once
and only inside the play whose pattern is `laptop-xps`, and the limit-aware
`--list-hosts` output must show that play matching exactly one host for
`--limit laptop-xps` and zero hosts for the other two hosts. Plain
`--list-tasks` alone cannot provide the reject direction — it lists every
play regardless of `--limit` — which is why the camera tasks live in their
own host-scoped play in the first place.

CI and the development host can validate none of the following, and no such
claim is made: the real `8086:645d` hardware and its sensor/media graph, the
target machine's actual TPM/LUKS state, the real apt transaction against
Canonical's servers, the OEM boot, suspend/resume, or a single frame of
video capture. These must be exercised on `laptop-xps` following the README's
apply, reboot and camera verification steps. The pre-flight guards are
fail-closed by construction, but passing guards are not camera certification.

## Native test boundary

### Home Manager correctness audit

All modules under `home/`, the flake composition, generated activation code,
KConfig output and desktop startup files were reviewed against the pinned
Home Manager/plasma-manager definitions and KDE 6.8 sources. Evaluation reports
no Home Manager warnings. The host modules intentionally contain only verified
hardware comments; all three currently share the same user configuration.

The audit corrected additional defects that successful package builds did not catch:

- Added `qdbus` to the desktop profile: generated panel/wallpaper scripts call it,
  but the original assembled profile only had it as a transitive dependency.
- Replaced plasma-manager's top-level runner with a pinned Bash runner that also
  invokes child scripts using Bash. The pinned upstream scripts declare `/bin/sh`
  but use `trap ERR`, which Ubuntu's Dash does not support. The regression test
  checks failure tracking, successful retry and avoiding a second application.
- The SDDM session now loads Home Manager's session-variable script and preserves
  its Ubuntu/Snap/default-profile search paths, locale and portal environment.
  Those values are published to D-Bus as well as systemd. Sourcing is tested with
  `TERM` unset, as in a graphical login, without executing a real session.
- Kate now explicitly uses the installed Noto Sans Mono font instead of the
  plasma-manager default, Hack, which was not installed.
- D-Bus activation files are linked individually so unrelated applications can
  retain their files in the same user directory.

The new generated-configuration test invokes the actual pinned KConfig writer in
a temporary home twice, verifies byte-for-byte idempotence, preserves an unrelated
user setting and checks the resulting Kröhnkite, Wofi, shortcut and Kate settings.
It also verifies installed theme names and startup commands. KWin 6.8's
`PlacementCentered` is **5** (`src/options.h`); the existing rule value was correct.

The shared Bash startup policy was verified against the pinned Home Manager
`ab97a5d` file and activation code, not against a live activation: with no backup
option configured (`home.backupFileExtension`, `home.backupCommand` and
`home.overwriteBackup` are all unset), `home.file.<path>.force` makes the
collision check skip `.bashrc`, `.profile` and `.bash_profile`, and the linking
step directly replaces a differing regular file or a foreign symlink at those
paths instead of moving it to a backup name. Two upstream edge cases remain: an
existing regular file that is byte-identical to the generated source is skipped
and left as a regular file rather than converted to a symlink, and forced paths
are prefix-matched, so later managed paths beginning with `.bashrc`, `.profile`
or `.bash_profile` also skip collision checks and need review for the same
policy. A real directory at one of these paths still fails linking and aborts
activation; forced replacement never recursively removes directories. These are
generated-configuration conclusions: destructive collision handling has not been
exercised on a live system here, so the on-host apply steps in the README remain
the actual coverage for it.

System-level integrations are outside Home Manager's scope. In particular, native
KDE privileged helpers (for example PowerDevil backlight controls) need their
system D-Bus/Polkit integration reviewed on Ubuntu; installing a user package alone
does not register root services. The current playbook does not install Nix KDE
privileged helper services. These controls are not certified by the user-package
build or widget tests.

`scripts/check` is the repeatable validation entry point. The graphical smoke
check uses Xvfb, private D-Bus, temporary HOME/XDG paths and a software Qt Quick
renderer in the Nix build sandbox. It loads the requested widgets in a panel
containment using `plasmoidviewer`, checks for QML/import/runtime errors, and
confirms Wofi stays running. Native plugin shared-library dependencies and the
wallpaper's complete JPEG decoding are checked separately.

A complete nested Plasma Wayland session was attempted, but could not be
validated in this hardware-free sandbox:

- KWin 6.8's `--virtual` backend segfaulted in
  `KWin::RenderDevice::eglShareContext()` without a render device (confirmed by GDB).
- The nested X11 backend rejects Xvfb because it requires DRI3 1.2+.
- Running plasmashell alone on Xvfb also failed because current shell screen
  management depends on KWin. Standalone widget loading is the supported test used here.

The passing widget smoke test does **not** certify Wayland startup, actual
panel geometry, tiling, rendering on Intel hardware, PAM, SDDM, PipeWire portals,
NVIDIA compute, or Ansible runtime idempotence. Those checks must run on the
actual Ubuntu machines, using the steps in the README. No VM, container,
production vault, system apply or real Home Manager activation was used.

Ansible lint passes its production profile; its pinned dependencies emit Python
and Ansible API deprecation notices. These are tool dependency notices, not
playbook lint failures.

## Sources checked

- [Ubuntu 26.04 releases](https://releases.ubuntu.com/26.04/)
- [Ubuntu Resolute archive](https://archive.ubuntu.com/ubuntu/dists/resolute/)
- [Ubuntu system utility replacements: sudo-rs](https://ubuntu.com/server/docs/reference/other-tools/sudo-rs)
- [Nix flake update](https://nix.dev/manual/nix/stable/command-ref/new-cli/nix3-flake-update.html)
- [Home Manager non-NixOS graphics integration](https://nix-community.github.io/home-manager/usage/gpu-non-nixos.html)
- [plasma-manager](https://github.com/nix-community/plasma-manager), plus the pinned module implementations
- [Nixpkgs Plasma integration reference](https://github.com/NixOS/nixpkgs/blob/5adc50831c259f87faeb09ddf930d43597197473/nixos/modules/services/desktop-managers/plasma6.nix)
- [Kröhnkite](https://codeberg.org/anametologin/Krohnkite), plus packaged XML and shortcut definitions
- [Kara](https://github.com/dhruv8sh/kara)
- [Window Title Plasma 6.6+ fork](https://github.com/harunkrl/plasma6-window-title-applet)
- [Panel Colorizer](https://github.com/luisbocanegra/plasma-panel-colorizer)
- [PlasMusic Toolbar](https://github.com/ccatterina/plasmusic-toolbar)
- [Wofi manual](https://man.archlinux.org/man/wofi.1.en)
- [SDDM configuration reference](https://github.com/sddm/sddm/blob/develop/data/man/sddm.conf.rst.in)
- [SDDM session model filtering](https://github.com/sddm/sddm/blob/develop/src/greeter/SessionModel.cpp)
- [KDE bug 515299: prompt submissions dropped when authentication starts too soon](https://bugs.kde.org/show_bug.cgi?id=515299)
- [freedesktop Desktop Entry specification: recognized keys](https://specifications.freedesktop.org/desktop-entry-spec/latest/recognized-keys.html)
- [Ubuntu `xserver-xorg` package](https://packages.ubuntu.com/resolute/xserver-xorg)
- [Ansible release/support matrix](https://docs.ansible.com/projects/ansible/latest/reference_appendices/release_and_maintenance.html)
- [Ansible issue #85837: validate sudo become plugin against sudo-rs](https://github.com/ansible/ansible/issues/85837)
- [Ansible issue #87423: become fails for Ubuntu 26.04 hosts](https://github.com/ansible/ansible/issues/87423)
- Official [Dracula GTK/KDE](https://github.com/dracula/gtk) and [Konsole](https://github.com/dracula/konsole) sources
- [Dell OEM vendor archive](http://dell.archive.canonical.com/) (`resolute/somerville`)
- [v4l2-relayd upstream and 0.2.0 packaging](https://launchpad.net/v4l2-relayd)
- [LP #2175824: TPM FDE missing components for Intel MIPI camera](https://bugs.launchpad.net/canonical-kernel-snaps/+bug/2175824)
- [systemd-cryptenroll](https://www.freedesktop.org/software/systemd/man/latest/systemd-cryptenroll.html)
