# Application modules

All hosts import browser-addons, web-apps and productivity from home/common.nix.
The research workstation and laptop-xps additionally import development and imaging;
the 2-in-1 does not by default. Change imports to select other combinations.

Firefox installs signed AMO extensions and updates them independently of Nix.
Zotero retains its existing version-pinned policy. Consent-O-Matic and I Still
Don't Care About Cookies may overlap; disable one if a site misbehaves.

## Vicinae and Bitwarden

All three desktop hosts install Vicinae, the official Bitwarden (rbw) extension
and rbw through the shared Home Manager desktop composition. BMRC remains a
separate CLI-only profile and receives none of these packages. Bitwarden
Desktop remains installed by the productivity module and owns the SSH-agent
socket. The SSH-agent environment is scoped to the user session; no native
Kubuntu SSH-agent, PAM or system service is replaced.

Configure the Bitwarden SSH-agent preference and complete one-time rbw account
setup manually. Credentials and rbw authentication state stay in user-managed
runtime/home state, never in Nix settings or Git. Meta+G opens the extension's
browse-vault command directly using the pinned extension package's generated directory ID. See the [Bitwarden/Vicinae runbook](bitwarden-vicinae.md).

The pinned Bitwarden extension is patched at build time to use the Nix-provided
wl-copy --sensitive helper for every Copy action. This supplies KDE's
x-kde-passwordManagerHint=secret marker in the same clipboard offer as the
pasteable text. Vicinae's built-in clipboard provider is explicitly configured
to ignore password-marked selections as well. If the helper is missing or fails,
the extension fails closed instead of copying without the marker. Ordinary
Klipper history remains enabled and unchanged. Bitwarden Desktop's separate
password-copy path still requires its own live MIME-marker verification.

The six FirefoxPWA entries use stable identifiers and manifest-less website
mode so authenticated portals need not publish a public manifest. Sign in with
the Oxford account. Verify the SharePoint tenant and redirect destinations;
change the URLs if Oxford uses a different tenant. The FirefoxPWA runtime may
need first-run installation; check the installed package's runtime instructions.
PWA sessions are separate from regular Firefox; do not assume extension sync.

VS Code extensions and settings are owned by Microsoft's Settings Sync, not Nix.
Sign in and enable Sync in VS Code. OpenCode's global opencode.json is managed
by Home Manager; credentials remain outside Nix. OneDrive is the abraunegg
client (pkgs.onedrive); authenticate and review a dry run before enabling sync.
Fiji's bundled updater is disabled by its pinned Nix package. QuPath uses the
official pinned Linux release inside a private FHS environment.

Ansible owns sshfs (FUSE helper), OpenConnect's NetworkManager plugin (Cisco
AnyConnect protocol) and tailscaled. Ansible configures the official Tailscale stable DEB822 apt
source for Ubuntu 26.04 (resolute), with a repository-scoped vendor signing
key, removes the superseded tailscale.list, and refreshes apt metadata before
installing. First-run check mode skips package installation when the source
is not yet available. The vendor endpoint and live installation require
verification on the target host.
Set tailscale_enabled false in inventory to opt out. No VPN credentials or
connection profiles are provisioned. Authenticate separately using tailscale up
and KDE's network settings. No automatic OneDrive sync is enabled.

Validation required: run scripts/check-static and nix flake check, then
scripts/apply --check on each actual host. Verify PWA launches, Firefox
extension installation, QuPath JavaFX launch, Fiji, VS Code Sync and VPN
connectivity in a real session. No live host checks were run for this change.

## Yogurt Hybrid Meeting silent audio

All three Kubuntu desktop hosts receive a user-scoped PipeWire Pulse drop-in
from `home/desktop/yogurt-hybrid-audio.nix`. Kubuntu still owns the PipeWire
binaries, services and hardware. The drop-in only loads PipeWire's built-in
`module-null-sink` as `yogurt_hybrid_silent`, with monitor source
`yogurt_hybrid_silent.monitor`. A null sink has no connection to physical
speaker hardware, so audio sent to it is available on its monitor without
being played by the laptop speakers.

The virtual sink is created at PipeWire Pulse startup but is **not** made the
normal default. For a hybrid meeting, save the current defaults first:

```sh
pactl get-default-sink
pactl get-default-source
```

Then switch both defaults for the meeting:

```sh
pactl set-default-sink yogurt_hybrid_silent
pactl set-default-source yogurt_hybrid_silent.monitor
```

Start the conferencing application after switching where possible. Existing
playback streams may stay connected to their previous sink; inspect
`pactl list short sink-inputs` and move the meeting application's stream to
`yogurt_hybrid_silent` with `pactl move-sink-input <ID> yogurt_hybrid_silent`.
Yogurt's Linux recorder captures the default output's monitor as its
`them` track. Its upstream recorder tests verify that when a monitor is the
default input it does not mis-record that monitor as the `me` microphone
track. The meeting application's microphone must use the silent monitor or
be muted in the conferencing app; apps explicitly bound to a physical
microphone can bypass the default-source setting. Also keep Yogurt's own
microphone control muted for this workflow.

At the end of the meeting, restore the exact sink and source names recorded
before switching:

```sh
pactl set-default-sink <previous-sink-name>
pactl set-default-source <previous-source-name>
```

Move any remaining meeting playback stream back to the restored sink if
needed. This is a per-meeting routing choice, not a permanent system mute.
No microphone hardware, system-wide PipeWire policy, APT package, or
BMRC HPC configuration is changed. The drop-in takes effect when
`pipewire-pulse` starts; after Home Manager activation, restart the user
`pipewire-pulse.service` or log out and back in, then verify the sink with
`pactl list short sinks` and the monitor with `pactl list short sources`.
Do not also run `pactl load-module` manually when the persistent drop-in
has loaded, as that would create a duplicate sink.

## Firefox customization

Edit home/applications/firefox/userChrome.css for browser UI styles and
userContent.css for page styles. Cascade supplies layout; userContent.css is intentionally comment-only.
Firefox Color owns the browser palette independently of desktop flavour. All hosts enable legacy stylesheets and can set
desktop.firefox.preferences in common.nix or individual host files.

For example, in the appropriate host module:

```nix
desktop.firefox = {
  profilePath = "xxxxxxxx.default-release"; # Replace with actual directory
  preferences = {
    "browser.tabs.warnOnClose" = true;
  };
};
```

Find the existing profile's Root Directory in about:profiles. Leave
profilePath null for safe discovery of an existing registered profile, or
select an eligible relative profile explicitly. Home Manager links only the
two CSS files and never generates profiles.ini or user.js. Back up affected
CSS outside Git, close Firefox, and resolve foreign CSS conflicts manually.
Preferences are changeable policy defaults. Restart Firefox after changes.

## Krohnkite gaps

All hosts use 5 logical pixels between tiles and 10 at each usable screen
edge; a sole tile is not automatically maximized. These settings do not
change floating windows or fullscreen behavior. Log out/in or reload
Krohnkite after activation and verify the tile layout on the live desktop.
The pinned Codeberg tag could not be retrieved during implementation;
verify these option names against the installed script's config schema.

## Tridactyl

All hosts install Tridactyl from Mozilla Add-ons and expose the pinned
tridactyl-native messenger to Firefox through Home Manager. No curl-based
native installer is required. Edit home/applications/firefox/tridactylrc
for custom mappings and settings. The managed default is `set newtab about:blank`;
this changes the destination, not the signed extension's manifest override.
The owner reported Firefox 161.0 and Tridactyl 1.25.1 Carpenter; see the
[versioned new-tab documentation](https://github.com/tridactyl/tridactyl/blob/1.25.1/src/static/newtab.md).
The pinned native messenger is 0.4.1. The installed signed manifest and live
behaviour still require verification. On restricted pages use Ctrl+Comma to
reach Tridactyl. Firefox Color selection remains user-managed.
After activation restart Firefox, open Tridactyl and run `:native` to check
native messaging, then `:source` to load the managed configuration. Back
up an existing ~/.config/tridactyl/tridactylrc before activation if present.
After sourcing, test Ctrl+T, the new-tab button, :tabopen with and without a URL,
and the default new-tab mapping. Verify restart and repeat activation. Sourcing
may restore the managed default after a user changes it; rollback requires
restoring the prior setting, not just removing the rc line. Home Manager does
not itself source extension state.
Native messaging enables local operations requested by the extension; only
add trusted commands to the configuration. Live testing is still required.

## Scientific illustration and diagrams

All hosts receive yEd Graph Editor (pkgs.yed, version 3.25.1 in the pinned
nixpkgs revision), with a declarative desktop entry, and a BioRender FirefoxPWA
using the official sign-in URL. yEd is proprietary freeware and its pinned
source uses an archived upstream download; fetching/building remains unverified.
BioRender recommends Chrome, so verify FirefoxPWA login and editor behavior
before relying on it. Institutional authentication remains user-managed.

## Computational workflows

The research workstation and laptop-xps import home/applications/workflows.nix
for Nextflow (26.10.0 in the pinned nixpkgs), with its packaged Java runtime.
Ansible installs Apptainer from Ubuntu 26.04 universe on those same hosts
(apptainer_enabled in inventory). The 2-in-1 is excluded by default; enable
both the module and inventory flag to add it. No global namespace/AppArmor
relaxation or setuid installation is performed. Pipeline configuration,
container caches and execution profiles remain writable and project-owned.

Validate as the regular user after deployment:

```sh
apptainer version
nextflow -version
apptainer exec docker://alpine:3.22 /bin/true
nextflow run hello
```

For pipelines that support it, select their Apptainer profile (often
`-profile apptainer`); otherwise use Nextflow's `-with-apptainer` with
a pipeline that defines container images. Verify actual container execution
on Ubuntu, including AppArmor/user namespaces and GPU support if needed.
Do not disable AppArmor globally to fix a runtime error.

## Rounded windows and outlines

All hosts use KDE Rounded Corners (matinlotfali/KDE-Rounded-Corners).
Ansible adds the upstream project's Launchpad PPA for resolute using\nansible.builtin.deb822_repository and installs kwin-effect-roundcorners.\nThe signing key is discovered from the HTTPS Launchpad API and scoped to\nthe source via Signed-By; it is not a repository-pinned fingerprint.\nThe old playbook-generated .list filenames are removed; any manually added\nPPA entries or old globally trusted signing keys require administrator review. This is a third-party apt source, not Ubuntu's
official archive. No Nix KWin or Qt plugin is loaded. Home Manager writes
the kwinrc Round-Corners group through plasma-manager; the settings are
based on upstream v0.11.0's schema. The package itself follows apt updates.

Defaults: 10 px corner radius, 2 px active Dracula purple (#bd93f9) outline,
2 px inactive Dracula muted blue (#6272a4) outline, no secondary outlines.
Tiled windows retain rounding and outlines; maximized and fullscreen windows
do not. Native decoration shadows are left at their upstream default.

After applying, log out and back in and check System Settings > Window
Management > Desktop Effects > Rounded Corners. Run
`qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects`
and check for kwin4_effect_shapecorners. Verify tiled, floating, maximized
and fullscreen windows. KWin upgrades can invalidate the effect ABI;
check for a matching PPA rebuild if the effect stops loading. No automatic
source builds or KWin restarts are performed. To disable, set the plugin
enable flag false and reapply; remove the apt package and PPA separately
if desired. First-run check mode skips source creation if python3-debian is missing\nand skips package resolution when the PPA has not actually been added. Live compatibility and apt installation
remain unverified.

## Graphics and interactive Nix

All hosts receive GIMP and Inkscape from the pinned nixpkgs via the productivity
module. Home Manager writes ~/.config/nix/nix.conf with
`extra-experimental-features = nix-command flakes` for interactive commands.
Existing system Nix settings are preserved. Back up and merge any existing
user nix.conf before activation; Home Manager does not force replacement.
Bootstrap/apply retain their existing explicit feature flags for first use.

All six FirefoxPWA launchers have explicit local SVG desktop icons. The
Microsoft and ChatGPT icons are sourced from a pinned dashboard-icons
revision; BioRender uses an original DNA pictogram. Existing PWA IDs and
URLs are preserved. Launcher icons are declarative; runtime window/taskbar
matching depends on FirefoxPWA and Plasma and must be checked live.


## Appearance and theming

The shared Catppuccin palette, application coverage, browser extension setup and outstanding KDE/SDDM safety gates are documented in catppuccin-theming.md.


## Application-local GPU acceleration

Kubuntu owns the display stack. Independent Nix Firefox and FirefoxPWA use
Home Manager's pinned nixGL Mesa wrapper; Vulkan and global GPU integration
remain disabled. The PWA CLI passes its environment to the selected browser
runtime, including an existing user runtime. No profile migration is needed.
The nixGL input follows the root nixpkgs pin; flake-utils and its systems input
are transitive dependencies.

For future applications, prefer distro packages for KDE-integrated software;
never wrap Plasma or KWin. Measure the actual renderer and representative
workload before wrapping independent OpenGL/EGL, WebGL, Electron or JavaFX/JOGL
applications. Blender, Krita, CAD viewers and Chromium are examples to assess,
not installation requests. Use `config.lib.nixGL.wrap` only where justified,
preserving final package customization, desktop entries and writable state.
Enable Vulkan only for a demonstrated need and verify device selection.
VA-API requires separate codec and video-engine testing; CUDA, OpenCL and
container compute are outside this mechanism. Never use NVIDIA offload here.
Recheck after pin updates and roll back to the previous Home Manager generation
if needed, without deleting profiles or application data.

### Application-local GPU acceleration audit (laptop-xps, 2026-12)

Evidence-based dispositions from the completed Phase 8 trials on the physical
laptop-xps host (Intel Arc 130V/140V, xe, renderD128, Mesa 26.3.1 via the
pinned nixGL Mesa wrapper). Cycle deltas are DRM fdinfo render (RCS) counters
on a matched drm client id and process identity, before/after ~15 s of
identical owner-performed UI activity; they prove client GPU execution, not
exact feature acceleration or speedup. CI cannot prove any of this.

| Application | Baseline (unwrapped) | Wrapped/integrated trial | Disposition |
| --- | --- | --- | --- |
| Firefox + FirefoxPWA | software/WebRender fallback | nixGL Mesa; accepted on XPS | wrapped (Phase 6) |
| Zotero 10.0.9 | no GL maps or render FDs; EGL failures | Mesa/GLVND loaded, renderD128, RCS +15.5M; owner passed all seven checks | wrapped via `config.lib.nixGL.wrap pkgs.zotero` |
| Obsidian 1.15.1 | EGL init fails (`Failed to get system egl display`), GPU process exits, software fallback | Mesa 26.3.1 EGL, client 330, RCS +19.5M; faster heading rendering reported | wrapped via `programs.obsidian.package` |
| VS Code 1.148.0 | `code --status`: every GPU feature software, GPU0 vendor/device 0x0000, no DRI FD | ANGLE (Intel, Mesa Intel(R) Graphics (LNL), OpenGL ES 3.2 Mesa 26.3.1) ACTIVE; client 357, RCS +55M over scroll/split/terminal flood | wrapped via `programs.vscode.package` |
| Fiji 20250514-1117 | 3D Viewer fails: JogAmp `libnativewindow_x11.so` cannot load `libXxf86vm.so.1`; nixGL-only also fails (no GL profiles) | libxxf86vm 1.1.7 launcher prefix composed with the nixGL Mesa wrapper: viewer + zoom restored, RCS +69.9M (carried-forward trial) | dependency + Mesa wrapper in `imaging.nix` |
| QuPath 0.7.0 | JavaFX ES2 pipeline fails to load `libprism_es2.so` (missing `libXxf86vm.so.1` inside FHS), silent software fallback | inside-FHS fix (libxxf86vm + mesa in targetPkgs, Mesa driver paths in the FHS profile): GLX context, client 379, RCS +50.6M over pan/zoom/annotation | FHS env fixed inside its boundary; pinned binary/launcher/desktop entry unchanged |
| Spotify 1.2.95.453 (Spicetify Catppuccin) | app itself passes `--use-gl=disabled`; render node open but 0 cycles during the workload; slow view transitions reported by owner | not run: nixGL cannot re-enable a client-side switch, and the pinned spicetify module's `createdPackages`/`spicedSpotify` are read-only with no final-output wrap hook | retained unwrapped (upstream-intended software rendering); re-evaluate only if upstream enables GPU rendering |
| Bitwarden Desktop 2026.11.0 | upstream `app.disableHardwareAcceleration()`: GPU process has `--use-gl=disabled`, no DRI FDs; locked UI renders fine | not run: upstream design; wrapping would not change the app's choice and risks its patched internal references/native messaging | retained unwrapped; core-dump restriction and CLI preserved |

Regression checks live in the flake's `wrapped-apps-${host}` checks:
wrapped bins route through `nixGLCombinedWrapper-Intel`, Zotero's
insecure-ESR exception stays the exact single-entry list (Firefox policy
preservation itself is guarded by the pre-existing `graphics-${host}`
checks), Fiji's launcher chain carries the libxxf86vm prefix after the nixGL
setup, QuPath's FHS rootfs contains libXxf86vm and the Mesa DRI drivers with
the profile exports, Obsidian/VS Code stay research/all-host scoped as
before, Spotify and Bitwarden stay unwrapped, and Bitwarden keeps
`ulimit -c 0`. Zotero's MIME/scheme handlers are declared unchanged in
`home/applications/firefox/default.nix` but are not separately asserted by
these checks. The existing `graphics-${host}` and runtime-ownership checks
still guard the global boundaries: no session-wide graphics variables, no
desktop runtime changes, the single sanctioned Panel Colorizer exception
unchanged.

Limitations and outstanding live acceptance (run on the real hosts, never
claimed from CI): workstation-orcrb and laptop-xps-2in1 application trials
not yet performed; Zotero exact WebRender backend and external-handler
environment isolation; Obsidian obsidian-cli through the wrapped package and
writable-state regressions; VS Code Settings Sync/CLI; Fiji clean shutdown,
plugin/updater behavior and exact JOGL context renderer; QuPath JVM identity
and diagnostic flags; browser/PWA codec and video-engine acceptance from the
root plan. VA-API is a separate video path and was not part of these trials.
CUDA/OpenCL/compute GPU use is out of scope for this mechanism.

Rollback: the changes are confined to `home/applications/{imaging.nix,
firefox/default.nix, productivity.nix, development.nix}` plus the focused
flake checks and this documentation. `git revert` those edits, rebuild and
activate the previous Home Manager generation (`./scripts/apply <host>
--home-only`), then restart the affected applications; profiles, vaults,
Zotero databases, PWA data and other writable application state are never
touched. No system/driver changes are involved, so no system rollback is
required. Recheck launcher/MIME routing after any rollback or pin update.


## LibreOffice, Zotero and language support

LibreOffice is installed as a shared Home Manager application on
`workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1` through
`home/applications/libreoffice.nix`. It uses `pkgs.libreoffice-qt` for
the standalone Qt application build. Kubuntu continues to own Plasma, Qt,
Mesa/OpenGL and the system graphics stack. The existing Writing/Work
workspace profiles and LibreOffice window-class aliases already cover the
suite, so they are not duplicated here.

Hunspell spell dictionaries are provided by
`pkgs.hunspellDicts.de_DE` (German, Germany) and
`pkgs.hunspellDicts.en_GB-ize` (British English, `-ize` spelling).
Do not add `en_GB-ise`: both British variants install the same `en_GB`
dictionary filename. LibreOffice's pinned default language resources
already include German and British English. Select the required language
for text or paragraphs in Writer; no global document language is forced.

### Local grammar-checker status

WritingTool 26.10 is the selected candidate for local/offline grammar
checking. Upstream says it requires Java 17 or later and LibreOffice 24.2
or later, and runs locally without a network connection by default. The
pinned LibreOffice recipe meets the documented LibreOffice minimum and
builds with Java support enabled by default.

**WritingTool 26.10 is pinned and staged, but is not automatically
registered.** The fixed official `.oxt` URL is
`https://writingtool.org/writingtool/releases/WritingTool-26.10.oxt`.
The SHA-256 supplied for this artifact is
`22002f803654856f78e16e72b18905e32f92184d83db3a08f7557b496de29eae`;
Nix `fetchurl` enforces it when the artifact is fetched, and the build fails
if the downloaded bytes do not match. The artifact is staged at
`~/.local/share/writingtool/WritingTool-26.10.oxt`.

Install it once for the current LibreOffice user through **Tools → Extension
Manager → Add**, select the staged `.oxt` file, and choose the user
installation (not a system-wide installation). Restart LibreOffice Writer.
Home Manager only stages a read-only store-backed file; it does not register
the extension, edit `registrymodifications.xcu`, or mutate the LibreOffice
user profile. To remove the registered extension, use Extension Manager;
removing the Nix package alone only removes the staged artifact.

WritingTool's upstream default is local/offline and does not exchange
document text over the network. The upstream LanguageTool language list
includes English (GB) and German (Germany). The exact embedded rule modules,
effective Java 17+ runtime, local operation with network access disabled,
and grammar behaviour for both locales still require verification in the
real Writer session. Do not substitute the public LanguageTool service or
enable a remote endpoint. Grammar support is not considered accepted until
those tests pass.


### Zotero Writer integration

Zotero remains the existing `pkgs.zotero` installation with its profile,
database, attachments and credentials user-managed. After LibreOffice is
available, perform the one-time integration from Zotero:

1. Open **Settings → Cite → Word Processors**.
2. Select **Install LibreOffice Add-in** (or reinstall it if an existing
   integration is broken).
3. Restart LibreOffice Writer.
4. Confirm the Zotero toolbar/menu appears, then insert a test citation
   and bibliography and refresh them after reopening the document.

LibreOffice's pinned Nixpkgs build has Java support enabled by default.
The effective Java runtime must still be confirmed in a real session;
do not add another JDK or modify `JAVA_HOME` pre-emptively. See Zotero's
[manual installation instructions](https://www.zotero.org/support/word_processor_plugin_manual_installation).

### Graphics and validation boundary

No NixGL wrapper is included. `targets.genericLinux.gpu.enable` remains
disabled, and Kubuntu continues to provide the graphics driver interface.
A NixGL decision requires a reproducible graphics-driver interoperability
failure on a real host; a missing library, Java runtime, font or Qt plugin
is not sufficient evidence.

Build-time validation should run `scripts/check-static`, formatting and
`nix flake check` for all three Home Manager configurations. Live validation
is separate: launch Writer, Calc and Impress in each Kubuntu Plasma Wayland
session; test file dialogs, rendering, document round-trips, spelling,
grammar with network access disabled, Java and Zotero citation insertion,
and record the unwrapped graphics result per host. No graphical host tests
are claimed by this repository change.


## Catppuccin LibreOffice application colours

The LibreOffice appearance assets are vendored from
[catppuccin/libreoffice](https://github.com/catppuccin/libreoffice) at
upstream commit `ffcbb74525eb2837b214cd5a3f2570eb7b1f3dc0` (MIT licensed).
The Peach-accent `.soc` palette and `.xcu` application-colour scheme are
staged for the selected desktop flavour: Latte, Frappé, Macchiato or Mocha.
The accent follows the existing Catppuccin Peach desktop accent.

Home Manager stages the selected assets and
`~/.local/share/catppuccin-libreoffice/apply-theme.py`; it does not modify
the LibreOffice profile during activation. To apply the theme for the first
time:

1. Open LibreOffice and go to **Tools → Options → LibreOffice → Appearance**.
2. Enable **Enable application theming**, if it is not already enabled.
   This allows LibreOffice to create its user-owned
   `registrymodifications.xcu` file.
3. Close every LibreOffice window.
4. Run:

   ```sh
   python3 ~/.local/share/catppuccin-libreoffice/apply-theme.py
   ```

The helper copies the selected `.soc` palette into the active LibreOffice
profile `user/config` directory and appends only the selected Catppuccin
application-colour `.xcu` item to `registrymodifications.xcu`. It validates
both XML inputs, creates a timestamped backup, preserves all existing
registry entries and original bytes, and is idempotent. It refuses to guess
when multiple LibreOffice profiles exist; pass `--profile-dir` to select
one. It does not replace the registry file or change the application-theming
toggle. Do not run it while LibreOffice is open.

Restart LibreOffice and select **Catppuccin <flavour> - peach** under
**Tools → Options → LibreOffice → Appearance** / application colours.
The `.soc` file supplies the named palette for drawing and chart colours.
A later desktop flavour change stages a different asset pair; rerun the
helper with LibreOffice closed to register that flavour. Previously
registered Catppuccin schemes remain available for selection.

The upstream installer script is deliberately not used because it rewrites
`registrymodifications.xcu`. This repository uses the upstream assets but a
narrow, user-invoked merge to protect unrelated LibreOffice preferences.
The vendored upstream MIT licence is at
`home/applications/libreoffice-theme/LICENSE`.
