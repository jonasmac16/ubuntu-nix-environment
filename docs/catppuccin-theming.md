# Catppuccin theming

## Shared palette

The shared palette in home/desktop/catppuccin-palette.nix is the source of truth for Latte, Frappé, Macchiato and Mocha. Mocha remains the default. Key Mocha values are Base #1e1e2e, Text #cdd6f4, Surface 2 #585b70, and Peach #fab387 (desktop accent and focus). Red, yellow, green and blue retain their semantic roles for errors, warnings, success and information.

The existing Peach virtual-desktop indicator and Rounded Corners outline are intentionally retained. The Catppuccin Mocha Peach KDE colour-scheme file is byte-for-byte the same Git blob as the official Catppuccin KDE v0.4.0 generated colour-scheme asset. Existing KSyntaxHighlighting and Konsole theme data also remain in place. No new Catppuccin/Nix module or blanket module enablement is introduced.

## Host and application inventory

The three host files select these configurations. All hosts import home/common.nix, which includes shared desktop, application, shell and terminal modules.

| Host | Profile(s) | Host-specific configuration |
| --- | --- | --- |
| workstation-orcrb | Research | Research and development tools; Intel display path and NVIDIA compute-only hardware |
| laptop-xps | Laptop + Research | Research tools and internal eDP 125% scaling startup script |
| laptop-xps-2in1 | Laptop | Minimal workspace profile; no Research profile |

The shared modules configure Firefox, Zotero, FirefoxPWA, Bitwarden Desktop/CLI, GIMP, Inkscape, PDFpc, yEd, Obsidian, OneDrive and Spotify. The Research profile adds VS Code, OpenCode, Fiji, QuPath and Nextflow. Konsole and Kate are Kubuntu-owned applications with Home Manager-managed settings. Alacritty, Wofi and Starship use user-level settings. This is a static inventory derived from the checked-in host and profile modules, not a live package inventory collected from physical machines.

| Application / component | Existing or added integration | Coverage and limits |
| --- | --- | --- |
| GTK3 | Official catppuccin/gtk package through Home Manager | All four flavours and Peach accent |
| GTK4 | Existing GTK settings and upstream theme package | Native theme inheritance only; no unsupported libadwaita CSS injection |
| KDE colour scheme | Official Catppuccin KDE-generated Mocha Peach colour scheme | Existing four flavour files retained; native Breeze widget style stays selected |
| KDE global theme, Aurorae and splash | Official Catppuccin KDE v0.4.0 Mocha Peach data assets are vendored at an immutable upstream commit and assembled by Home Manager | Automatically selected for Mocha only. Latte, Frappé and Macchiato retain their existing Breeze global theme; no KDE/Qt runtime component is added |
| Panel Colorizer 8 | Existing owner-authorised native extension; Home Manager owns its JSON config | Now follows System/View background and text colours; existing opacity, blur, shadow and panel layout retained |
| Cursors | Official catppuccin/cursors package | Selected flavour with Peach accent |
| Icons | Catppuccin Papirus folder integration | Papirus-Light for Latte; Papirus-Dark for dark flavours; Peach folder tint |
| SDDM | System-owned Ansible configuration | Breeze remains enabled; Catppuccin is blocked pending actual greeter runtime and Qt/QML verification |
| Firefox | Existing Firefox and enterprise policy; optional profile CSS | Firefox Color is installed by AMO policy; official Mocha Peach theme requires first-run Firefox Color activation. Cascade layout only; browser palette independent of desktop flavour |
| Stylus | Added Mozilla-signed AMO extension | Original owner-supplied 136 Catppuccin UserCSS import; first-run import into Stylus required |
| Dark Reader in Firefox | Existing AMO extension retained | First-run Catppuccin/Mocha colour setup and custom selection value required |
| FirefoxPWA | Separate FirefoxPWA runtime and distribution policy | Dark Reader added to this runtime independently; existing six PWA identities unchanged |
| VS Code | Official catppuccin/vscode extension already configured | Shared flavour selection; accent customisation is not forced because upstream theme generation writes inside the extension directory and the Nix-store-managed extension is immutable |
| OpenCode | Built-in Catppuccin theme and existing agent palette | Shared flavour and distinct agent meanings retained |
| Spotify | Official catppuccin/spicetify theme through pinned Spicetify Nix | Shared flavour; official accent selection remains in Spotify settings |
| Alacritty | Official Catppuccin theme data from pinned Nixpkgs | Shared flavour; font, 80% opacity and blur retained |
| Konsole | Existing repository-managed Catppuccin colour schemes | Kubuntu executable and profiles retained |
| Kate | Existing repository-managed Catppuccin KSyntaxHighlighting theme data | Kubuntu executable and editor settings retained |
| Wofi | Existing palette-driven stylesheet | Peach selection/focus treatment |
| Starship | Existing Catppuccin palette | Peach prompt accent; semantic success/error colours retained |
| Bitwarden Desktop/CLI | No dedicated Catppuccin port configured | Existing installation and vault data remain untouched |
| Zotero | No dedicated theme applied | Pinned connector retained; database, profile, attachments and sync remain app-owned |
| GIMP, Inkscape, yEd | No verified Catppuccin integration applied | Native application settings remain unchanged; document and diagram colours preserved |
| Fiji, QuPath | No verified supported Catppuccin integration applied | Scientific imagery, LUTs, annotations and analysis outputs are not recoloured |
| Obsidian | Explicitly excluded | Theme, vault settings and plugins stay application-managed for cross-platform synchronisation |
| Nextflow, PDFpc, OneDrive | No supported theme selected | Existing application and sync configuration unchanged |

## KDE Plasma and Panel Colorizer

The repository contains the official generated Catppuccin Mocha Peach colour scheme. This branch now packages the official Catppuccin KDE v0.4.0 Mocha Peach global theme, Classic Aurorae decoration and splash-screen assets as user data. The source files are vendored byte-for-byte from commit `6606b5179cfc1e9ba5c3b6b70e15c468e2dddca2`; `home/desktop/themes/kde-v0.4.0/UPSTREAM-SHA1SUMS` records each upstream Git blob ID, and the regression test recomputes those IDs from the committed bytes. The upstream MIT licence is included.

`home/desktop/kde-theme.nix` assembles the pre-generated files into `~/.local/share/plasma/look-and-feel/Catppuccin-Mocha-Peach` and `~/.local/share/aurorae/themes/CatppuccinMocha-Classic` through Home Manager's XDG data ownership. It builds no Plasma, KWin, Qt, KDE Frameworks, QML runtime or native extension. `home/desktop/appearance.nix` selects `Catppuccin-Mocha-Peach` when the shared flavour is `mocha`; all three other flavours retain the previous Breeze Dark global theme and their existing flavour-specific colour schemes. Breeze remains the Plasma widget style.

The pinned plasma-manager's theme startup command applies the upstream global-theme `contents/defaults` once on first login because `overrideConfig = false`. Upstream defaults set the Catppuccin colour scheme, Peach cursor, Classic Aurorae decoration, no decoration border, Plasma theme name and splash-screen ID. They do not declare panel layouts, desktop applet layouts, virtual desktops, Krohnkite settings, shortcuts, wallpaper or autostart entries. Existing declarative wallpaper, panel, virtual desktop and KWin configuration remain separately managed by this repository. The upstream installer is not run. The global theme does set `BorderSize=None` and `BorderSizeAuto=false`; the interaction between Aurorae, Krohnkite's `noTileBorder` and the Rounded Corners KWin effect still requires visual validation on Kubuntu 26.04.

Panel Colorizer v8.0.0's upstream enum defines System as sourceType 1. Its preset schema uses systemColor, systemColorSet = "View", and names such as backgroundColor and textColor. The panel background now inherits the System/View background role and widget text inherits System/View text. Existing 0.8 alpha, blur, shadow, panel height, widget order, wallpaper and Peach workspace indicator remain unchanged. Visually verify by changing KDE colour schemes between Mocha and Latte. The global Aurorae/splash package itself is available only for Mocha in this change, while the Panel Colorizer continues to follow the selected system colour roles.

### KDE theme first-run and rollback

Home Manager places the global-theme and Aurorae directories in XDG user data and plasma-manager selects the global theme on first login. No `plasma-apply-lookandfeel` command is run manually. After activation, verify in System Settings that **Catppuccin-Mocha-Peach** is installed and selected, and that **CatppuccinMocha-Classic** is the active window decoration. Check that the splash screen is readable and that the no-border Aurorae defaults do not interfere with Krohnkite or Rounded Corners. Confirm the panel widgets, virtual desktop names/order, wallpaper, shortcuts and window rules have not changed.

To roll back, restore the previous Home Manager generation, then select the previous Breeze global theme and Breeze window decoration in System Settings if Plasma has already applied the first-login defaults. The upstream Aurorae/global-theme directories are Home Manager symlinks and disappear when the generation is reverted. The existing colour scheme files remain available.

## SDDM safety gate

The official Catppuccin SDDM v1.1.2 release contains catppuccin-mocha-peach-sddm.zip, SHA-256 6c7a3d438a4e5d6f9a8bc099a6c43912dc30fa973515b637e03d94fe40311feb. Its README warns that the theme may not work properly when SDDM runs an X11 greeter. This implementation environment cannot inspect the target hosts' effective greeter display server, actual Qt6 QML import set or fallback-login readiness. The repository's existing Ansible flow explicitly selects Breeze and configures its wallpaper. This branch therefore preserves Breeze and its wallpaper task rather than enabling an unverified greeter theme.

Before enabling Catppuccin SDDM, use a Kubuntu 26.04 test VM to verify Wayland greeter compatibility, resolve actual missing Qt6 QML modules against the Resolute archive, inspect the downloaded archive and theme metadata, add checksum-verified Ansible provisioning, preserve Breeze and prove TTY rollback. Do not change SDDM ownership, PAM, authentication, autologin, session selection, display server or service lifecycle. Do not restart SDDM during provisioning.

## Firefox, Stylus and Dark Reader

### Firefox theme and CSS

The official Catppuccin Firefox port provides themes through Firefox Color. The signed Mozilla add-on is installed by the existing Firefox `Extensions.Install` policy using the AMO `firefox-color` slug. Mozilla currently lists Firefox Color 2.1.7 (last updated 15 September 2020); its AMO listing states compatibility with Firefox 57.0a1 and later. Because this release is old, verify that Firefox Color still opens and applies a theme on the installed Firefox version before relying on it. Theme activation remains a supported first-run UI action, not an enterprise-policy setting. Install or open Firefox Color, then apply the official [Catppuccin Mocha Peach theme](https://color.firefox.com/?theme=XQAAAAI_BAAAAAAAAABBqYhm849SCicxcUcPX38oKRicm6da8pvlVVvtDqsqN_7GEOBm_ykToWVWr9yRtvQ1As01G9ez1TrrsEuNMK4izbSRi68rxgJjVbkRqe40Q3xUwYxYQvySHSWhXpSjP79AaqrTIJB5QfNXtvkTpxcPxdIkQoN8qnHvhokYehrXmligFaTtHr_0uQrfS2GqSTWkjkblPsG2nQYvSaAw3RopWoTQ2PqPx1ijt-Dbyhm7__UMPp1e-cpezJT5blE8zOv9VI73caNG4cMZE2BbjxKq7_84ct1suIQSixsPp2F2n2FPa0a7CICMUqe86zPBwsEPd6LlQxOOSK0hofnrKgfnSx7ZBIYhhKVIysucUP4d9sV8zhvF8JTGEeh18tWPl-v9wXXitCxulSW1PELNAb4nu3m328P1oZ8dHHIyADl9M7FhP4Dm3pfbDPdgCqX9q3c5iuCOLItnfBnJ0cTFttVea3jl1qkMXlCfn7oJEjWetpatuQCM1TiPUMZpCkdRrBGi3Sg7bfzd_qlITQjSPVvJnd1FeKvy__r5wAS). Do not register or migrate browser profiles to apply it. Firefox Color is the sole repository-designated browser palette authority, independent of desktop flavour. Cascade retains layout and theme-derived variables; userContent.css imposes no palette. Unsupported internal surfaces use native Firefox fallback colours. Existing profiles and extension storage remain writable; only owned CSS links are managed.

### Firefox privacy and startup

Regular Firefox uses locked Mozilla enterprise policies: NewTabPage is disabled, Homepage is about:blank with homepage-locked startup, and selective SanitizeOnShutdown clears cache, cookies and website storage, browsing/download history, form history and active logins on normal shutdown. Site preferences are retained. Downloads and OfflineApps are deprecated separate policy keys and are covered by History and Cookies respectively in modern Firefox. Bookmarks and downloaded files are not targeted. Website authentication must be repeated; unsynchronised website data may be lost. Shutdown cleanup is not private browsing and abnormal termination can interrupt it. Existing cookie exceptions or external SSO may affect observed login behaviour. FirefoxPWA retains its independent policies and authentication. No direct profile database deletion is performed. Verify about:policies and test with disposable site data before relying on cleanup. See https://mozilla.github.io/policy-templates/.

### Cascade browser layout

Cascade uses the upstream keyboard-driven configuration with security and permission indicators retained. It is an optional userChrome layout pinned to upstream commit `52dd00e76348bab226701c6316a8b6581549d21b`. Firefox Color remains the colour authority; local Peach focus and active-tab accents are removed without suppressing native focus. Activation discovers an unambiguous existing regular Firefox profile, with an optional explicit override, and links managed CSS without overwriting unmanaged files or generating profile registration or user.js. See [Cascade activation and rollback](../home/applications/firefox/cascade/README.md). Live Firefox compatibility remains unverified; FirefoxPWA and extension policies are unchanged.

### Stylus import

The signed Mozilla Add-ons Stylus extension is added to the existing Firefox extension install list using the AMO slug styl-us. Its Firefox ID is {7a7a4a92-a2a0-41d1-9fd7-1e92480d612d}. Home Manager exposes the exact owner-supplied export at ~/.config/stylus/import.json. Import it once through Stylus Manager > Manage > Import. The file contains 136 enabled Catppuccin styles with Latte light, Mocha dark and Peach accent values.

The official customizer has no documented reproducible command or API established in this work, so no export was reconstructed or generated. The owner-supplied file is retained unchanged. The export's patchCsp setting is true. This setting is retained as supplied; CSP patching changes how Stylus applies styles to sites whose policy would otherwise block a userstyle. Only trusted styles should be enabled and sensitive sites should be checked. No Stylus IndexedDB, UUID mapping or extension-owned storage is written by Home Manager.

### Dark Reader

Follow the official Catppuccin Dark Reader README. In Dark Reader UI select More > All Settings > Advanced > Dev Tools > Enable design prototype. Then use See all options > Colors > Color Scheme: Catppuccin. For Mocha set Background #1e1e2e, Text #cdd6f4, and change Selection from Automatic to Custom #585b70. Dark Reader does not expose a Peach accent in the documented preset, so no unsupported accent is added.

The supplied Stylus export contains many domains and some multi-domain, URL-prefix and regular-expression patterns. A complete safe Dark Reader exclusion list cannot be derived from domain names alone. Keep Dark Reader enabled; use its per-site switch or ignore list on pages where an active Catppuccin Stylus style already provides the theme. Check authentication, payment, document and scientific canvas pages individually.

FirefoxPWA is a separate Firefox runtime. Dark Reader is force-installed through that runtime's own policy and must be configured separately from regular Firefox. The six existing PWA IDs, URLs, icons, names and launch behavior are unchanged. The existing toolbar patch hides the extension bar; temporarily expose the toolbar or use the extension settings keyboard/menu entry during first-run setup, then restore the managed toolbar behavior. Never overwrite PWA profile storage or site registrations.

### Browser acceptance (December 2026)

The owner confirmed Firefox Color Mocha Peach activation, import of the supplied 136 Stylus styles, Firefox Dark Reader configuration, representative double-theming prevention, independent FirefoxPWA Dark Reader configuration and functional acceptance of all six PWAs: Microsoft Teams, Oxford Outlook, ACMT SharePoint, ChatGPT, Oxford OneDrive and BioRender. These are owner-reported live results for the tested session, not CI results or proof of verification on all three hosts. Exhaustive rendering of all 136 styles and independent review remain outstanding.

Teams in native light mode exhibited excessively blue foregrounds under Dark Reader. The owner verified the iterative local fix, including neutral text, Peach hover and active navigation icons, and improved search placeholder contrast. See [Dark Reader setup and rollback](../home/applications/firefox/dark-reader/README.md) and the [Teams dynamic fix](../home/applications/firefox/dark-reader/teams-dynamic-fix.txt). This manually applied, Mocha-specific fix is not an official Catppuccin port. No extension storage or PWA policies are changed.

## Development and terminal applications

The official VS Code Catppuccin extension and shared flavour selection are already declared. Its accent setting is documented upstream, but the upstream theme notes that generated theme files are written into the extension directory. The existing extension is Nix-store-managed and must not be made mutable or unpinned as a side effect. Do not conflict with Settings Sync. A Peach accent can be enabled in a future change using the upstream Catppuccin/Nix built theme module or a reviewed extension ownership model.

OpenCode already uses its built-in Catppuccin theme and the existing per-agent palette mapping. Spotify uses the official Catppuccin Spicetify theme; upstream supports four flavours and instructs users to select the accent in Spotify itself. Alacritty, Konsole, Kate, Wofi and Starship already use official or repository-managed Catppuccin data. Konsole and Kate executables remain Kubuntu-owned.

## New dependencies and reproducibility

| Dependency | Source | Integrity and ownership | Notes |
| --- | --- | --- | --- |
| Stylus UserCSS import | Owner-supplied Stylus JSON; metadata references Catppuccin Userstyles 2026.08.16 | Original JSON committed unchanged; exposed by Home Manager | Manual Stylus import; no generated replacement |
| Stylus Firefox extension | Mozilla Add-ons styl-us | Signed latest XPI through Firefox enterprise policy | Mozilla owns extension updates |
| Firefox Color extension | Mozilla Add-ons firefox-color | Signed latest XPI through Firefox enterprise policy | Firefox Color 2.1.7 was last updated 15 September 2020; validate live compatibility before relying on it |
| Dark Reader in FirefoxPWA | Mozilla Add-ons darkreader, ID addon@darkreader.org | Signed latest XPI through FirefoxPWA-specific policy | Separate from regular Firefox |
| Panel Colorizer | Existing Nixpkgs 8.0.0 package | Existing pinned Nixpkgs revision | No new package or runtime exception |

No flake input, flake.lock entry, application version, host package selection, runtime ownership exception or user-data migration is introduced by this change.

## Validation

Automated regression tests validate the shared four-flavour palette, Peach and Surface 2 values, Panel Colorizer system roles, preserved opacity/blur/shadow, Stylus JSON format and metadata, AMO policy entries, separate FirefoxPWA policy and existing six PWA identifiers.

Run these commands on a machine with the repository toolchain:

- python3 -m json.tool home/applications/firefox/stylus/import.json
- python3 scripts/test-catppuccin-theme.py
- python3 scripts/test-browser-theming.py
- nix fmt -- --ci
- ./scripts/check
- git diff --check

The GitHub connector can create commits and PRs but cannot execute local Nix, Ansible, shell or graphical checks. GitHub Actions must run before approval. CI still cannot prove SDDM greeter startup, Plasma rendering, Panel Colorizer live theme following, Firefox profile behavior, extension UI behavior, PWA authentication or image-canvas correctness.

## Rollback

- Home Manager: select a previous generation with home-manager generations and activate the listed generation. Revert this branch and reactivate to remove the managed Stylus import symlink and restore previous panel/browser configuration.
- Panel Colorizer: the previous Home Manager generation restores its explicit palette values.
- Firefox: disable or remove only Stylus from about:addons. Do not delete Firefox profiles or databases. Restore extension settings from Stylus/Dark Reader exports if needed.
- FirefoxPWA: revert the Dark Reader policy and rebuild the PWA runtime. Do not delete PWA profiles or site registrations.
- KDE/SDDM: no global theme or SDDM theme is enabled by this branch; Breeze stays available as the system greeter.

## Official upstream references

- Catppuccin ports catalogue: https://catppuccin.com/ports/
- Catppuccin palette: https://github.com/catppuccin/palette
- Catppuccin KDE v0.4.0 and commit 6606b5179cfc1e9ba5c3b6b70e15c468e2dddca2: https://github.com/catppuccin/kde/tree/v0.4.0
- Catppuccin SDDM v1.1.2: https://github.com/catppuccin/sddm/releases/tag/v1.1.2
- Catppuccin GTK: https://github.com/catppuccin/gtk
- Catppuccin cursors: https://github.com/catppuccin/cursors
- Catppuccin Papirus folders: https://github.com/catppuccin/papirus-folders
- Panel Colorizer v8.0.0: https://github.com/luisbocanegra/plasma-panel-colorizer/tree/v8.0.0/package/contents/ui
- Catppuccin Firefox: https://github.com/catppuccin/firefox
- Firefox Color AMO listing and version history: https://addons.mozilla.org/firefox/addon/firefox-color/ and https://addons.mozilla.org/firefox/addon/firefox-color/versions/
- Stylus AMO listing: https://addons.mozilla.org/firefox/addon/styl-us/
- Stylus import/export FAQ: https://github.com/openstyles/stylus/wiki/FAQ
- Catppuccin Userstyles: https://github.com/catppuccin/userstyles
- Catppuccin Userstyles customizer: https://catppuccin-userstyles-customizer.uncenter.dev/
- Catppuccin Dark Reader: https://github.com/catppuccin/dark-reader
- Firefox enterprise policies: https://mozilla.github.io/policy-templates/
- FirefoxPWA: https://github.com/filips123/PWAsForFirefox
- Catppuccin VS Code: https://github.com/catppuccin/vscode
- Catppuccin Spicetify: https://github.com/catppuccin/spicetify
- Spicetify Nix: https://github.com/Gerg-L/spicetify-nix
- Home Manager options: https://nix-community.github.io/home-manager/options.xhtml
- Ansible documentation: https://docs.ansible.com/
