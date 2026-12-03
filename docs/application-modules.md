# Application modules

All hosts import browser-addons, web-apps and productivity from home/common.nix.
The research workstation and laptop-xps additionally import development and imaging;
the 2-in-1 does not by default. Change imports to select other combinations.

Firefox installs signed AMO extensions and updates them independently of Nix.
Zotero retains its existing version-pinned policy. Consent-O-Matic and I Still
Don't Care About Cookies may overlap; disable one if a site misbehaves.

The five FirefoxPWA entries use stable identifiers and manifest-less website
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
AnyConnect protocol) and tailscaled. Before applying, ensure the official
signed Tailscale apt repository for Ubuntu 26.04 is configured if the package
is not available from existing apt sources; see https://tailscale.com/download/linux .
Set tailscale_enabled false in inventory to opt out. No VPN credentials or
connection profiles are provisioned. Authenticate separately using tailscale up
and KDE's network settings. No automatic OneDrive sync is enabled.

Validation required: run scripts/check-static and nix flake check, then
scripts/apply --check on each actual host. Verify PWA launches, Firefox
extension installation, QuPath JavaFX launch, Fiji, VS Code Sync and VPN
connectivity in a real session. No live host checks were run for this change.
