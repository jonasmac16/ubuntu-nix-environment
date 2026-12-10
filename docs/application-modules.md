# Application modules

All hosts import browser-addons, web-apps and productivity from home/common.nix.
The research workstation and laptop-xps additionally import development and imaging;
the 2-in-1 does not by default. Change imports to select other combinations.

Firefox installs signed AMO extensions and updates them independently of Nix.
Zotero retains its existing version-pinned policy. Consent-O-Matic and I Still
Don't Care About Cookies may overlap; disable one if a site misbehaves.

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

### Pending application audit

Zotero (PDF/connector), Fiji (JOGL/3D Viewer), QuPath (JavaFX/FHS), VS Code
(Electron/terminal/Sync), Obsidian (vault/Canvas), Bitwarden Desktop (unlock and
browser integration), and Spotify (final Spicetify theme/playback) remain
unwrapped pending application-specific renderer and workload evidence. Fiji,
QuPath and VS Code remain research-only; the others remain all-host apps.
QuPath may require integration inside its FHS boundary; Spotify must preserve
the final themed package. No sandbox relaxation is permitted.

Live acceptance remains pending: compare Intel WebRender/WebGL and supported
VA-API codecs on each host, all six PWA launchers, native messaging, profiles,
portal dialogs and external distro handlers. Check that host applications do
not inherit incompatible Nix library paths. Generic builds cannot prove GPU use.
