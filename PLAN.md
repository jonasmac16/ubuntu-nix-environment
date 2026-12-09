# PLAN.md — Comprehensive Catppuccin Theming Integration

## 1. Goal

Implement a comprehensive, reproducible Catppuccin theming configuration across the Kubuntu workstation environment, prioritising official Catppuccin ports, supported application-specific integrations and declarative configuration.

**Execution instruction for ChatGPT web:** Act as the implementation agent in this session. Use connected GitHub tools to inspect the repository, create the feature branch, commit changes and open a pull request. Consult official upstream documentation using web research. Execute the plan rather than merely suggesting code. Shell commands below are applicable only where an authorised execution environment exists; otherwise use GitHub branch/file/commit operations and GitHub Actions for validation. Report unavailable checks and never claim they passed. Request the original `import.json` attachment if it is inaccessible. No OpenCode, slash commands or external coding agent is required. Do not deploy to physical hosts or merge the PR without owner approval.

### Target repository

[https://github.com/jonasmac16/ubuntu-nix-environment](https://github.com/jonasmac16/ubuntu-nix-environment)

- Base branch: `kubuntu`

- New branch: `feat/deeper-catppuccin-theming`

- Operating system: Kubuntu 26.04 LTS

- Desktop environment: KDE Plasma 6, Wayland

- System provisioning: Ansible

- User configuration: Nix, Home Manager and plasma-manager

### Target hosts

- `workstation-orcrb`

- `laptop-xps`

- `laptop-xps-2in1`

Preserve existing host-specific application selections and hardware configurations.

### Target appearance

- Default flavour: Catppuccin Mocha

- Primary accent: Peach (`#fab387`)

- Browser text selection: Surface 2 (`#585b70`)

- Background: Base (`#1e1e2e`)

- Foreground: Text (`#cdd6f4`)

Preserve support for Latte, Frappé and Macchiato through the existing shared flavour configuration.

Peach should be used for accents, focus indicators and active states wherever officially supported. Preserve semantic colours for warnings, errors, success, syntax highlighting and other meaningful distinctions.

## 2. Mandatory constraints

1. Read and follow the repository's `AGENTS.md` before modifying anything.

2. Never remove, replace or disable an existing application as part of this task.

3. Never delete an existing browser profile, PWA, application database, vault, credential store or user document.

4. Preserve application versions and host-specific package selections unless an explicitly justified compatibility requirement necessitates a change.

5. Prefer official Catppuccin ports over third-party themes and handwritten CSS.

6. Prefer native Home Manager options and supported application configuration interfaces.

7. Use immutable upstream revisions, release assets and verified hashes for reproducible theme assets.

8. Do not run remote installation scripts during deployment.

9. Do not introduce Nix-built Plasma, KWin, Qt or KDE Frameworks runtime components into the Kubuntu desktop.

10. Preserve the existing explicitly authorised Panel Colorizer native extension exception without expanding it.

11. Preserve Firefox and FirefoxPWA's separate runtime architecture.

12. Preserve application synchronisation mechanisms.

13. Do not modify Obsidian's theme, vault configuration or plugins. Obsidian theming is managed within Obsidian itself to support cross-platform synchronisation.

14. Do not introduce credentials or other sensitive information into Git or the Nix store.

15. Do not merge the resulting pull request without owner approval.

16. Do not claim graphical or hardware verification from static checks alone.

The owner explicitly authorises SDDM appearance changes. This does not authorise changing its authentication mechanism, PAM configuration, display server, session discovery or service ownership.

## 3. Official upstream references

Consult the README, installation instructions, release history, supported configuration options and source files of each relevant upstream project.

### General Catppuccin resources

| Resource | URL |
| - | - |
| Catppuccin organisation | [https://github.com/catppuccin](https://github.com/catppuccin) |
| Official ports catalogue | [https://catppuccin.com/ports/](https://catppuccin.com/ports/) |
| Official palette | [https://github.com/catppuccin/palette](https://github.com/catppuccin/palette) |
| Style guide | [https://github.com/catppuccin/catppuccin](https://github.com/catppuccin/catppuccin) |
| Catppuccin Nix | [https://github.com/catppuccin/nix](https://github.com/catppuccin/nix) |

### Desktop and system appearance

| Component | Upstream repository |
| - | - |
| KDE Plasma | [https://github.com/catppuccin/kde](https://github.com/catppuccin/kde) |
| SDDM | [https://github.com/catppuccin/sddm](https://github.com/catppuccin/sddm) |
| GTK | [https://github.com/catppuccin/gtk](https://github.com/catppuccin/gtk) |
| Cursors | [https://github.com/catppuccin/cursors](https://github.com/catppuccin/cursors) |
| Papirus folders | [https://github.com/catppuccin/papirus-folders](https://github.com/catppuccin/papirus-folders) |
| Panel Colorizer | [https://github.com/luisbocanegra/plasma-panel-colorizer](https://github.com/luisbocanegra/plasma-panel-colorizer) |
| SDDM runtime | [https://github.com/sddm/sddm](https://github.com/sddm/sddm) |

### Browser integrations

| Component | Upstream resource |
| - | - |
| Firefox theme | [https://github.com/catppuccin/firefox](https://github.com/catppuccin/firefox) |
| Catppuccin userstyles | [https://github.com/catppuccin/userstyles](https://github.com/catppuccin/userstyles) |
| Userstyles documentation | [https://userstyles.catppuccin.com/](https://userstyles.catppuccin.com/) |
| Userstyles customizer | [https://catppuccin-userstyles-customizer.uncenter.dev/](https://catppuccin-userstyles-customizer.uncenter.dev/) |
| Dark Reader theme | [https://github.com/catppuccin/dark-reader](https://github.com/catppuccin/dark-reader) |
| Dark Reader | [https://github.com/darkreader/darkreader](https://github.com/darkreader/darkreader) |
| Stylus | [https://github.com/openstyles/stylus](https://github.com/openstyles/stylus) |
| Stylus AMO | [https://addons.mozilla.org/firefox/addon/styl-us/](https://addons.mozilla.org/firefox/addon/styl-us/) |
| Dark Reader AMO | [https://addons.mozilla.org/firefox/addon/darkreader/](https://addons.mozilla.org/firefox/addon/darkreader/) |
| FirefoxPWA | [https://github.com/filips123/PWAsForFirefox](https://github.com/filips123/PWAsForFirefox) |
| Firefox policies | [https://mozilla.github.io/policy-templates/](https://mozilla.github.io/policy-templates/) |

### Applications and terminal utilities

| Component | Candidate official port |
| - | - |
| VS Code | [https://github.com/catppuccin/vscode](https://github.com/catppuccin/vscode) |
| Spotify | [https://github.com/catppuccin/spicetify](https://github.com/catppuccin/spicetify) |
| Alacritty | [https://github.com/catppuccin/alacritty](https://github.com/catppuccin/alacritty) |
| Konsole | [https://github.com/catppuccin/konsole](https://github.com/catppuccin/konsole) |
| Kate | [https://github.com/catppuccin/ksyntaxhighlighting](https://github.com/catppuccin/ksyntaxhighlighting) |
| Starship | [https://github.com/catppuccin/starship](https://github.com/catppuccin/starship) |
| Wofi | [https://github.com/catppuccin/wofi](https://github.com/catppuccin/wofi) |
| Yazi | [https://github.com/catppuccin/yazi](https://github.com/catppuccin/yazi) |
| Micro | [https://github.com/catppuccin/micro](https://github.com/catppuccin/micro) |
| Bat | [https://github.com/catppuccin/bat](https://github.com/catppuccin/bat) |
| Fzf | [https://github.com/catppuccin/fzf](https://github.com/catppuccin/fzf) |
| Btop | [https://github.com/catppuccin/btop](https://github.com/catppuccin/btop) |
| OpenCode | [https://github.com/anomalyco/opencode](https://github.com/anomalyco/opencode) |

Verify that every candidate port exists, remains maintained and supports the installed application version. The official ports catalogue is authoritative for discovering additional integrations.

### Configuration infrastructure

- Nixpkgs: [https://github.com/NixOS/nixpkgs](https://github.com/NixOS/nixpkgs)

- Home Manager: [https://github.com/nix-community/home-manager](https://github.com/nix-community/home-manager)

- Home Manager options: [https://nix-community.github.io/home-manager/options.xhtml](https://nix-community.github.io/home-manager/options.xhtml)

- plasma-manager: [https://github.com/nix-community/plasma-manager](https://github.com/nix-community/plasma-manager)

- Spicetify Nix: [https://github.com/Gerg-L/spicetify-nix](https://github.com/Gerg-L/spicetify-nix)

- Ansible documentation: [https://docs.ansible.com/](https://docs.ansible.com/)

Use the versions actually pinned in `flake.lock`, not assumptions based on the latest documentation.

## 4. Files to inspect and modify

Inspect the repository tree before editing. The following paths reflect the existing architecture or proposed new files.

### Existing files

- `AGENTS.md`

- `README.md`

- `flake.nix`

- `flake.lock`

- `home/common.nix`

- `home/desktop/theme.nix`

- `home/desktop/catppuccin-palette.nix`

- `home/desktop/appearance.nix`

- `home/desktop/default.nix`

- `home/desktop/panels.nix`

- `home/desktop/extensions.nix`

- `home/desktop/startup.nix`

- `home/desktop/alacritty.nix`

- `home/desktop/tools.nix`

- `home/desktop/themes/`

- `home/desktop/kwin/rounded-corners.nix`

- `home/applications/firefox/default.nix`

- `home/applications/firefox/addons.nix`

- `home/applications/firefox/customization.nix`

- `home/applications/firefox/userChrome.css`

- `home/applications/firefox/userContent.css`

- `home/applications/firefox/tridactylrc`

- `home/applications/web-apps.nix`

- `home/applications/patch-firefoxpwa-toolbar.py`

- `home/applications/development.nix`

- `home/applications/opencode-settings.nix`

- `home/applications/productivity.nix`

- `home/applications/spotify.nix`

- `home/applications/imaging.nix`

- `home/shell/starship.nix`

- `home/terminal/`

- `home/hosts/`

- `home/profiles/`

- `ansible/site.yml`

- `ansible/tasks/sddm-wallpaper.yml`

- `ansible/group_vars/`

- `scripts/check`

- `scripts/check-static`

- `scripts/check-kubuntu`

- `scripts/check-home-config.py`

- `scripts/check-runtime-ownership`

- `scripts/test-catppuccin-theme.py`

- `docs/architecture.md`

- `docs/application-modules.md`

- `docs/validation.md`

- `docs/kubuntu-migration.md`

### Proposed new files

- `PLAN.md`

- `docs/catppuccin-theming.md`

- `home/desktop/kde-theme.nix`

- `home/applications/firefox/stylus/import.json`

- `home/applications/firefox/stylus/import-mocha-peach.json`

- `home/applications/firefox/stylus/README.md`

- `home/applications/firefox/dark-reader/README.md`

- `ansible/tasks/sddm-theme.yml`

- `scripts/test-browser-theming.py`

- `scripts/test-sddm-theme.py`

Create additional modules only where they provide a clear ownership or maintenance benefit. Adapt proposed filenames to existing repository conventions.

## 5. Step-by-step implementation

### Step 1 — Establish the baseline and create the branch

1. Open the target repository through the connected GitHub tools; clone only if an authorised shell environment supports it.

2. Confirm the working tree is clean.

3. Fetch the latest `kubuntu` branch.

4. Record the starting commit SHA.

5. Create `feat/deeper-catppuccin-theming`.

6. Save this implementation plan as root-level `PLAN.md`.

7. Inspect existing open pull requests for overlapping changes.

8. Do not merge unrelated pull requests into this branch.

9. Run the baseline repository validation.

Commands:

```bash
git fetch origin
git switch kubuntu
git pull --ff-only origin kubuntu
git switch -c feat/deeper-catppuccin-theming

git status
git rev-parse HEAD

./scripts/check
```

Record any pre-existing validation failures before implementation.

### Step 2 — Inventory all applications

Enumerate installed applications from:

- Home Manager packages.

- Native Home Manager program modules.

- Ansible package declarations.

- Host-specific modules.

- Shared profiles.

- Firefox extensions.

- FirefoxPWA profiles and sites.

- KDE desktop utilities and extensions.

- Terminal applications.

Generate a baseline inventory for each of the three hosts.

Cross-reference every installed application against the official Catppuccin ports catalogue.

Classify each application as:

- Official Catppuccin theme available.

- Already correctly themed.

- Official theme available but not yet configured.

- Inherits system GTK or KDE appearance.

- Supports only partial theming.

- Requires manual configuration.

- No supported Catppuccin integration.

- Explicitly excluded.

Include research applications such as Zotero, Fiji, QuPath, GIMP, Inkscape and yEd in this audit.

Do not install applications merely because Catppuccin provides a theme for them.

For applications without a supported theme, retain their existing appearance or supported system-theme inheritance. Do not introduce fragile application patches.

Obsidian must be classified as explicitly excluded.

### Step 3 — Consolidate the shared palette

Inspect `home/desktop/theme.nix` and `home/desktop/catppuccin-palette.nix`.

Retain the existing shared flavour mechanism.

Ensure the palette agrees with the official Catppuccin palette.

For Mocha, verify:

| Colour | Hex |
| - | - |
| Base | `#1e1e2e` |
| Mantle | `#181825` |
| Crust | `#11111b` |
| Surface 0 | `#313244` |
| Surface 1 | `#45475a` |
| Surface 2 | `#585b70` |
| Text | `#cdd6f4` |
| Peach | `#fab387` |
| Mauve | `#cba6f7` |
| Blue | `#89b4fa` |
| Green | `#a6e3a1` |
| Red | `#f38ba8` |
| Yellow | `#f9e2af` |

If beneficial, introduce a shared accent option with Peach as its default. Avoid duplicating or unnecessarily restructuring the existing palette.

Retain the fixed Peach workspace indicator required by repository policy.

Evaluate `catppuccin/nix` as a possible integration dependency. Introduce it only if it reduces maintenance without conflicting with existing application settings or desktop runtime ownership.

Do not globally enable all Catppuccin modules.

### Step 4 — Implement the official KDE Catppuccin theme

Use the official `catppuccin/kde` repository.

Inspect its Plasma 6 installation script, generated assets, metadata and release history.

The v0.4.0 release is a suitable candidate to investigate because it includes pre-generated theme assets. Confirm the exact revision and compatibility before pinning.

Determine which assets are installed by the official upstream installer:

- KDE colour schemes.

- Global theme metadata.

- Aurorae window decorations.

- Splash screens.

- Any supported Plasma style assets.

- Cursor theme references.

Package these assets declaratively using a pinned Nix source or fixed-output derivation.

Prefer copying upstream-generated assets instead of reimplementing the upstream theme generator.

Install data assets into the appropriate user XDG directories through Home Manager.

Use the actual theme identifiers found in upstream metadata.

Configure plasma-manager to select:

- Official Catppuccin Mocha global theme.

- Official Mocha Peach colour scheme.

- Official Catppuccin window decoration, where compatible.

- Official Catppuccin splash screen.

- Catppuccin Peach cursors.

- Existing Papirus Dark icons with Peach folders.

Retain the native Breeze application and Plasma widget styles where prescribed by the official Catppuccin Plasma 6 port.

Do not introduce Kvantum, Lightly or another native theme engine unless explicitly approved as a separate architectural change.

Do not execute the upstream interactive installer during activation.

Do not use a global-theme application command that resets the user's desktop layout.

Preserve:

- Top panel layout.

- Existing widgets.

- Virtual desktop names and assignments.

- Krohnkite settings.

- Global shortcuts.

- Window rules.

- Rounded Corners settings.

- Wallpaper.

- Lock-screen wallpaper.

- Existing Wayland session configuration.

Verify the interaction between Aurorae decorations, Krohnkite border suppression and the Rounded Corners effect.

Use the upstream classic decoration as the initial candidate if a decoration choice is required. Record the selected variant and compatibility reasoning.

### Step 5 — Make Panel Colorizer follow the system

Inspect the exact Panel Colorizer version selected by the pinned Nixpkgs revision.

Read the upstream configuration schema and determine the supported system-colour source and colour-role identifiers.

Modify `home/desktop/panels.nix` to replace hard-coded panel background and widget foreground colours with system-derived colours.

Use the appropriate system background and text roles.

Preserve:

- Top panel position.

- Panel height.

- Existing widgets and order.

- 80% panel background opacity.

- Background blur.

- Existing shadow behaviour.

- Existing workspace indicator styling.

Do not guess numeric `sourceType` values or property names. Verify them against the installed version.

Confirm that changing the KDE colour scheme changes the Panel Colorizer appearance without requiring manually duplicated palette values.

Test both Mocha and Latte to verify genuine system-theme inheritance.

### Step 6 — Implement official Catppuccin SDDM theming

Use:

[https://github.com/catppuccin/sddm](https://github.com/catppuccin/sddm)

Select the official Mocha Peach release asset.

SDDM is system-owned, so this integration must be implemented through Ansible rather than Home Manager.

Inspect:

- The installed Kubuntu SDDM version.

- Its Qt version.

- Current greeter display server.

- Existing SDDM configuration precedence.

- Existing wallpaper provisioning tasks.

- Available Ubuntu 26.04 packages.

- Upstream theme QML imports.

- Upstream theme configuration and release assets.

The upstream documentation identifies Qt SVG and Qt Quick/QML components as dependencies. Its Debian package examples may not correspond exactly to the installed Qt6-based Kubuntu runtime.

Resolve the actual package names through the Ubuntu 26.04 archive and installed SDDM runtime. Install only missing dependencies required by the theme.

Never install a second SDDM, Qt or Plasma runtime from Nix.

Implement an idempotent Ansible task file, preferably `ansible/tasks/sddm-theme.yml`.

The tasks should:

1. Validate that distro-owned SDDM is installed.

2. Resolve the required distro-owned Qt/QML dependencies.

3. Retrieve a pinned official release asset with a verified SHA-256 checksum.

4. Validate the archive contents before extraction.

5. Install the theme under `/usr/share/sddm/themes/`.

6. Ensure files are root-owned and readable by the SDDM greeter.

7. Preserve the upstream licence.

8. Configure the official Mocha Peach theme through a narrowly scoped SDDM configuration drop-in.

9. Verify that no higher-precedence configuration silently overrides the selected theme.

10. Preserve existing unrelated SDDM configuration.

11. Integrate with the existing SDDM wallpaper tasks.

12. Preserve the existing wallpaper where compatible with the official theme's configuration.

13. Verify the installed theme metadata and required QML files.

14. Support safe Ansible check mode.

15. Avoid reporting changes on a converged second apply.

The intended SDDM configuration is equivalent to:

```ini
[Theme]
Current=catppuccin-mocha-peach
```

Verify the exact installed directory name before setting `Current`.

Use upstream-supported theme configuration overrides for the wallpaper, font and login panel.

Do not modify:

- PAM.

- Authentication settings.

- Autologin settings.

- Session selection.

- Default display manager.

- SDDM service ownership.

- Greeter display server.

- GPU drivers.

- Wayland compositor configuration.

Upstream notes that the theme may encounter problems with an X11 greeter. If the existing greeter is incompatible, report that as a blocker. Do not automatically switch the greeter to Wayland.

Preserve the existing Breeze theme as a fallback.

Do not restart SDDM automatically during provisioning. Restarting it can terminate the active graphical session.

Before enabling the new theme on a physical host:

- Confirm a working TTY.

- Confirm a fallback administrator login.

- Record the previous effective SDDM theme.

- Test the greeter using the distro-provided preview mechanism where available.

- Document a TTY-based rollback procedure.

Perform the first actual login test in a VM or on a suitable test host before wider deployment.

Update `AGENTS.md` narrowly if necessary to record the owner's explicit authorisation for SDDM appearance management, while preserving all existing runtime ownership constraints.

### Step 7 — Audit GTK, cursors and icons

Inspect the existing Catppuccin GTK, cursor and Papirus integrations.

Compare them with official upstream instructions.

Ensure:

- GTK3 uses the selected flavour and Peach accent.

- GTK4 uses the supported upstream theming mechanism where applicable.

- The cursor theme matches the selected flavour and Peach.

- Papirus folder colours use Peach.

- Dark flavours use the appropriate dark icon variant.

- Latte uses the appropriate light icon variant.

Do not globally inject unsupported CSS into libadwaita applications.

Do not set global Qt plugin or runtime search paths to Nix libraries.

Keep working integrations unchanged if they already meet these requirements.

### Step 8 — Implement official Firefox theming

Inspect:

- `home/applications/firefox/default.nix`

- `addons.nix`

- `customization.nix`

- `userChrome.css`

- `userContent.css`

Consult the official Catppuccin Firefox port.

Prefer the official Mocha Peach browser theme where it can be installed through a supported, reproducible mechanism.

Determine whether the official theme is available as a signed Firefox theme, Firefox Color configuration or another supported upstream format.

Preserve the existing Firefox profile registration policy.

Do not force the user to register a new profile.

Do not overwrite existing `profiles.ini`, `prefs.js`, `user.js` or browser databases.

Evaluate existing custom CSS for overlap with the official theme.

Retain only necessary supplemental CSS, including repository-specific behaviour that the official theme does not provide.

Ensure:

- Mocha browser chrome.

- Peach active-tab and focus accents where supported.

- Readable URL bar and menus.

- Consistent internal Firefox pages.

- Text selection colour `#585b70` where supported.

- Existing browser functionality remains intact.

If the official theme cannot be activated declaratively without manipulating unsupported profile storage, provide a supported first-run activation procedure.

### Step 9 — Install Stylus in Firefox

Use the official signed Stylus extension from Mozilla Add-ons.

Verify its extension identifier and installation URL.

Add it to the existing Firefox extension policy.

Preserve all currently installed extensions, including:

- Bitwarden.

- Consent-O-Matic.

- Dark Reader.

- I Still Don't Care About Cookies.

- Tridactyl.

- uBlock Origin.

- Zotero Connector.

- Any additional extensions present at the starting commit.

Preserve the pinned Zotero Connector version and hash.

Verify the extension installation mechanism against the pinned Firefox and Home Manager versions.

Do not disable extension signature verification.

### Step 10 — Integrate Catppuccin userstyles

The owner supplied a Stylus export named `import.json`.

Obtain the exact attachment from the planning conversation or request it from the owner if it is unavailable to the implementation agent.

Do not reconstruct the attachment from examples or partial excerpts.

Use the official customizer:

[https://catppuccin-userstyles-customizer.uncenter.dev/](https://catppuccin-userstyles-customizer.uncenter.dev/)

Target settings:

- Dark flavour: Mocha.

- Accent: Peach.

- Light flavour: Latte unless the owner-provided configuration specifies another preference.

- Preserve the supplied selection of enabled userstyles.

Investigate whether the customizer provides:

- A documented download endpoint.

- A stable generation API.

- A reproducible source-based generation mechanism.

- A supported command-line or build-time export procedure.

Prefer direct reproducible retrieval or generation if it can preserve the supplied style selection.

Do not rely on an undocumented or guessed API.

If a supported reproducible generation method exists:

1. Pin the customizer or userstyles source revision.

2. Record the generation command.

3. Record its dependencies and output checksum.

4. Validate the resulting Stylus import format.

5. Ensure no unexpected styles are added or omitted.

Otherwise:

1. Commit the supplied `import.json` unchanged after inspecting it for sensitive information.

2. Generate a separate Mocha Peach export through the official customizer if practical.

3. Store it as `import-mocha-peach.json`.

4. Document the generation date and upstream source.

5. Retain the original file for reproducibility.

Validate:

- JSON syntax.

- Stylus import compatibility.

- Style names and namespaces.

- Enabled states.

- Update URLs.

- Official upstream provenance.

- Supported flavour and accent variables.

- Absence of private URLs, tokens or credentials.

Use Peach for configurable accents and Mocha for dark variants.

Do not indiscriminately replace colour literals inside upstream CSS.

Preserve semantic colours and upstream metadata.

Configure CSP patching if required by the official Catppuccin instructions and supported by the installed Stylus version. Document its security implications.

Prefer a supported import mechanism.

If Stylus does not provide a safe declarative import interface, document a first-run import procedure using its native settings UI.

Do not overwrite extension-owned IndexedDB, UUID mappings or browser profile storage.

Ensure the configuration is accessible from a stable user-visible location.

### Step 11 — Configure Dark Reader in Firefox

Retain the existing Dark Reader extension.

Consult:

[https://github.com/catppuccin/dark-reader](https://github.com/catppuccin/dark-reader)

Use the official built-in Catppuccin colour scheme for Mocha.

Set:

| Setting | Value |
| - | - |
| Colour scheme | Catppuccin |
| Background | `#1e1e2e` |
| Text | `#cdd6f4` |
| Selection mode | Custom |
| Selection colour | `#585b70` |

Use the complete valid six-digit Surface 2 colour rather than the originally supplied incomplete `#585b7`.

Verify the current Dark Reader configuration interface.

Use supported managed settings or import functionality if available.

Otherwise, document the official first-run configuration procedure, including the design prototype setting if required by the installed version.

Preserve existing per-site preferences where possible.

Do not invent a Peach accent option if Dark Reader does not support one.

### Step 12 — Prevent conflicts between Stylus and Dark Reader

Use the official Catppuccin userstyles documentation to determine recommended interaction with Dark Reader.

Identify the domains covered by enabled Stylus styles.

Configure Dark Reader exclusions for websites where an enabled Catppuccin userstyle provides the intended theme.

Prefer site-specific exclusions over disabling Dark Reader globally.

Account for:

- Multiple domains in a single style.

- Subdomains.

- URL-specific styles.

- Regular-expression matches.

- Styles that depend on the website's native dark-mode setting.

Do not assume that all Stylus styles can be represented by simple domain exclusions.

If exclusion generation cannot be made reliable, document the supported manual exclusion procedure.

Verify that:

- Styled websites are not double-themed.

- Unstyled websites retain Dark Reader coverage.

- Users can disable theming for individual websites.

- Authentication and payment pages remain usable.

### Step 13 — Install and configure Dark Reader in FirefoxPWA

Inspect `home/applications/web-apps.nix`.

The existing FirefoxPWA package override installs enterprise policies into a separate runtime distribution directory.

Extend its existing `ExtensionSettings` with the verified Dark Reader extension identifier and official signed AMO installation URL.

Preserve the existing policy merge mechanism and toolbar patch.

Retain all existing PWA extensions.

Do not alter the existing PWA profile ID or site IDs.

Preserve all six existing web applications:

- Microsoft Teams.

- Oxford Outlook.

- ACMT SharePoint.

- ChatGPT.

- Oxford OneDrive.

- BioRender.

Preserve their URLs, icons, categories and launch behaviour.

Configure Dark Reader independently in the FirefoxPWA profile:

- Catppuccin Mocha.

- Background `#1e1e2e`.

- Text `#cdd6f4`.

- Custom selection `#585b70`.

Do not assume Firefox extension settings are synchronised into FirefoxPWA.

Verify whether the shared PWA profile allows configuration once for all six sites.

If the toolbar is hidden by the existing patch, document how the user can access Dark Reader settings without permanently changing the toolbar behaviour.

Check that Dark Reader does not break:

- Microsoft authentication.

- Teams messages and calls.

- Outlook messages and calendars.

- SharePoint documents.

- OneDrive file browsing.

- ChatGPT code blocks and interface.

- BioRender's scientific illustration canvas.

Use site-specific exceptions where required for application correctness.

Do not recolour scientific figures, images or document content in a way that changes their meaning.

### Step 14 — Theme Visual Studio Code

Use the official Catppuccin VS Code extension.

Inspect the pinned extension version and its supported settings.

Configure:

- Selected Catppuccin flavour.

- Peach accent.

- Official recommended workbench settings.

- Matching editor and terminal colours.

- Readable selection and focus indicators.

Preserve the existing writable extension directory and Settings Sync integration.

Do not overwrite unrelated user settings.

Do not remove existing extensions.

Do not force a configuration that conflicts with synchronisation without documenting the ownership decision.

### Step 15 — Theme OpenCode

Inspect the existing OpenCode configuration and supported built-in themes.

Retain the existing Catppuccin theme integration.

Ensure the selected flavour follows the shared configuration wherever supported.

Use Peach for primary emphasis or active-state accents if supported by the theme schema.

Preserve meaningful distinctions between plan, build, build-heavy, build-fast and other agents.

Do not modify:

- Models.

- Agent permissions.

- Agent responsibilities.

- Commands.

- Provider configuration.

- Credentials.

If a custom theme is required, derive it from the official palette and document why the built-in theme is insufficient.

### Step 16 — Refine Spotify theming

Inspect the existing Spicetify Nix integration.

Use the official Catppuccin Spicetify theme.

Verify the exact colour scheme identifiers and accent configuration supported by the pinned version.

Retain the selected flavour and apply Peach where officially supported.

Preserve Spotify and its existing functionality.

Do not introduce unrelated Spicetify extensions or modifications.

If Peach is not exposed as a supported accent, retain the official theme and document the limitation rather than creating an unnecessary fork.

### Step 17 — Theme terminal emulators and shell utilities

Audit the existing terminal configuration.

Use official Catppuccin ports for installed applications where supported.

#### Alacritty

- Official selected-flavour palette.

- Peach-compatible cursor and selection styling.

- Preserve existing font.

- Preserve 80% opacity.

- Preserve compositor blur.

#### Konsole

- Official Catppuccin colour scheme.

- Preserve existing profiles, font settings and shortcuts.

- Keep the executable distro-owned.

#### Kate

- Official Catppuccin KSyntaxHighlighting scheme.

- Match the selected flavour.

- Preserve editor settings and syntax semantics.

- Keep the executable distro-owned.

#### Starship

- Official Catppuccin palette.

- Peach primary prompt accents.

- Preserve existing prompt modules and layout.

#### Wofi

- Official Catppuccin stylesheet where compatible.

- Peach selection and focus states.

- Preserve existing launcher dimensions, fonts and behaviour.

#### Additional installed terminal applications

Investigate official ports for Yazi, Micro, Bat, Fzf, Btop and any other utilities discovered in the inventory.

Configure only applications already installed on the relevant hosts.

Preserve existing aliases, keybindings, shell integrations and command behaviour.

Do not introduce redundant tools merely to expand theming coverage.

### Step 18 — Audit remaining graphical applications

Review the application inventory generated in Step 2.

Investigate official or application-native theming for:

- Bitwarden Desktop.

- Zotero.

- GIMP.

- Inkscape.

- yEd.

- Fiji.

- QuPath.

- Other existing graphical applications.

Apply a theme only when supported by an official Catppuccin port or a reliable native application interface.

For GTK applications, prefer existing system-theme inheritance.

For Java, Electron and JavaFX applications, verify their actual supported theming mechanisms rather than assuming GTK integration.

For research and imaging applications, theme interface chrome only. Preserve image rendering, lookup tables, annotations, scientific figures and analysis outputs.

Do not introduce global Java or Electron environment overrides.

Document unsupported applications and retain them unchanged.

Obsidian remains excluded from all changes.

### Step 19 — Add permanent theming documentation

Create:

`docs/catppuccin-theming.md`

This document must contain:

1. The shared palette and accent policy.

2. The full application inventory.

3. The selected official Catppuccin port for each themed application.

4. Upstream repository and documentation URLs.

5. Pinned release versions, commit SHAs and asset hashes.

6. The upstream recommended installation procedure.

7. The repository's declarative equivalent.

8. Reasons for any deviations from upstream instructions.

9. Configuration ownership: Ansible, Home Manager or application-managed.

10. Supported flavour and accent options.

11. Required dependencies.

12. Manual first-run configuration steps.

13. Unsupported or partially supported integrations.

14. Known limitations.

15. Per-application validation instructions.

16. Rollback instructions.

17. Theme update procedures.

Include dedicated sections for:

- KDE Plasma.

- SDDM.

- Panel Colorizer.

- Firefox.

- Stylus.

- Dark Reader.

- FirefoxPWA.

- Development tools.

- Terminal applications.

- Scientific applications.

- Obsidian exclusion.

Update `README.md`, `docs/architecture.md`, `docs/application-modules.md`, `docs/validation.md` and the migration runbook where necessary.

Correct outdated descriptions encountered within the scope of this work.

Do not undertake unrelated documentation rewrites.

## 6. Dependency management

Prefer dependencies already available in the pinned Nixpkgs revision.

New dependencies may include:

- Pinned official Catppuccin KDE theme assets.

- Pinned official Catppuccin SDDM release assets.

- Missing distro-owned Qt/QML dependencies required by SDDM.

- Signed Stylus Firefox extension.

- Signed Dark Reader FirefoxPWA extension.

- Official application-specific theme assets.

- Catppuccin Nix modules, only if justified.

For every new dependency, record:

- Purpose.

- Upstream source.

- Version or commit.

- Integrity hash where applicable.

- Licence.

- Installation owner.

- Update procedure.

- Runtime compatibility requirements.

Do not perform a general flake update.

If adding a flake input, update only the necessary lockfile entries and inspect the complete `flake.lock` diff.

Do not change `home.stateVersion`.

Do not add new desktop runtime exceptions.

## 7. Automated verification

### Step 20 — Add regression tests

Extend existing tests or create narrowly scoped new tests.

Cover:

#### Shared palette

- Mocha remains the default.

- All four flavours evaluate.

- Peach remains the intended accent.

- Browser selection colour is `#585b70`.

#### KDE

- Official theme assets are present.

- Configured theme identifiers correspond to installed assets.

- No new native KDE runtime components enter the Home Manager profile.

- Existing panel, shortcut and workspace configuration is preserved.

#### Panel Colorizer

- System colour sources are selected.

- Hard-coded foreground and background overrides are removed where replaced by system inheritance.

- Opacity and blur are preserved.

#### SDDM

- Theme source is pinned and integrity-checked.

- Theme directory and configuration agree.

- Required dependencies are declared.

- Existing authentication and session settings are untouched.

- No automatic SDDM restart is introduced.

- Check mode is safe.

- Existing fallback theme remains available.

#### Browsers

- Firefox policy installs Stylus.

- Firefox retains Dark Reader.

- FirefoxPWA policy installs Dark Reader.

- Existing extensions remain present.

- Stylus import JSON parses successfully.

- Expected userstyle selection is preserved.

- Mocha and Peach settings are correct where supported.

- PWA identifiers, URLs and icons remain unchanged.

- Existing toolbar patch remains functional.

- No browser profile databases are overwritten.

#### Application preservation

Compare the pre-change and post-change application inventories for every host.

Verify that no existing application has been removed, disabled or replaced.

Confirm that Obsidian configuration has not been changed.

### Step 21 — Run repository validation

Run the existing authoritative validation workflow.

```bash
nix fmt
nix fmt -- --ci

./scripts/check

git diff --check
git status --short
```

The repository's `scripts/check` should exercise static validation and flake checks.

Where appropriate, run individual tests separately to diagnose failures.

Validate JSON assets using Python or jq.

For example:

```bash
python3 -m json.tool \
  home/applications/firefox/stylus/import.json \
  >/dev/null
```

Validate the generated export similarly if it exists.

Run the existing Ansible syntax checks and linting.

Evaluate all three host configurations and all four flavour variants.

Build each host's selected Home Manager activation package.

Inspect the runtime ownership checks.

Do not activate Home Manager on an unrelated machine.

Do not access production Vault secrets for CI.

Record exact commands, results and any unexecuted checks.

## 8. Live acceptance verification

### Step 22 — Test on Kubuntu

Use a real Kubuntu host or suitable VM.

Before applying:

- Back up relevant browser configuration.

- Export existing Stylus and Dark Reader settings if present.

- Preserve current Home Manager generations.

- Confirm a working TTY and fallback administrator login.

- Record the current SDDM theme.

- Review the Ansible check-mode output.

Run the repository's documented deployment procedure:

```bash
./scripts/apply "$(hostname -s)" --check --diff
./scripts/apply "$(hostname -s)"
```

Run only on an appropriate test host with the owner's authorisation.

Verify:

#### SDDM

- Official Mocha Peach login appearance.

- Wallpaper.

- Readable text and password field.

- User selection.

- Session selection.

- Successful authentication.

- Successful Plasma Wayland session startup.

- Working fallback theme and rollback instructions.

#### KDE Plasma

- Official Catppuccin global theme.

- Mocha Peach colour scheme.

- Window decorations.

- Splash screen.

- Lock screen.

- Existing workspace indicators.

- Existing panel layout.

- Working shortcuts and tiling.

- Rounded Corners.

- Correct GTK and KDE application appearance.

#### Panel Colorizer

- System-derived colours.

- 80% opacity.

- Blur.

- Correct foreground contrast.

- Theme changes propagate when switching between Mocha and Latte.

#### Firefox

- Official Catppuccin appearance.

- Stylus installation.

- Successful userstyles import.

- Mocha Peach website styling.

- Dark Reader Catppuccin colour scheme.

- Selection colour `#585b70`.

- No double-theming.

- Existing extensions and browsing functionality.

#### FirefoxPWA

- Dark Reader installed and active.

- Catppuccin Mocha colour scheme.

- Correct selection colour.

- All six PWAs launch.

- Existing authentication sessions remain intact.

- No broken application canvases or document rendering.

#### Other applications

- VS Code.

- OpenCode.

- Spotify.

- Terminal applications.

- GTK applications.

- KDE applications.

- Research and imaging applications.

Confirm existing application data and synchronisation remain intact.

Repeat the Ansible apply to verify convergence.

Mark unavailable physical-host or graphical tests as unverified rather than passed.

## 9. Rollback requirements

### Home Manager

Retain the previous generation.

Document how to select and activate it using:

```bash
home-manager generations
```

### KDE

Document how to restore the previous colour scheme, global theme and window decoration without resetting the desktop layout.

### SDDM

Document the exact managed drop-in and previous effective theme.

Provide a TTY-based procedure for restoring the previous working theme.

Do not require a functioning graphical greeter to perform rollback.

Do not delete the fallback Breeze theme.

### Firefox and FirefoxPWA

Document how to:

- Restore the previous browser theme.

- Disable or remove only the newly added extension if rollback is requested.

- Restore exported extension settings.

- Disable conflicting userstyles.

- Restore Dark Reader settings.

Never delete browser profiles or PWA registrations during rollback.

## 10. Final independent review

### Step 23 — Invoke the reviewer

After implementation and initial validation, perform a dedicated read-only review of the complete feature-branch diff against the starting commit. If a separate ChatGPT session or independent reviewer is available, provide it the branch and review materials below; otherwise perform a fresh structured self-review and explicitly label it as such, not independent review.

Give particular scrutiny to runtime ownership, SDDM compatibility and browser storage. If independent review is unavailable, report that limitation and leave independent review pending for the owner.

Provide the reviewers with:

- `PLAN.md`.

- `AGENTS.md`.

- Starting commit SHA.

- Complete Git diff.

- Dependency changes.

- Application inventories before and after.

- Test results.

- Upstream references.

- Known limitations.

- Unverified runtime behaviour.

The reviewer must independently assess:

1. Compliance with the approved plan.

2. Correct use of official Catppuccin sources.

3. Correct dependency pinning and integrity verification.

4. Kubuntu versus Nix runtime ownership.

5. SDDM login safety and rollback.

6. Ansible idempotence and check-mode correctness.

7. KDE theme compatibility.

8. Panel Colorizer system-colour inheritance.

9. Firefox and FirefoxPWA runtime separation.

10. Stylus import correctness.

11. Dark Reader settings and conflict prevention.

12. Browser profile and application data preservation.

13. Application package preservation.

14. Host-specific configuration preservation.

15. Obsidian exclusion.

16. Synchronisation compatibility.

17. Four-flavour evaluation support.

18. Documentation accuracy.

19. Security implications.

20. Unnecessary complexity and unrelated changes.

The reviewer must report findings without modifying files.

Classify findings as:

- Critical.

- High.

- Medium.

- Low.

- Informational.

### Step 24 — Address review findings

Resolve all valid critical and high-severity findings.

Resolve medium-severity findings within scope or document why they cannot be addressed.

Re-run affected tests after every substantive correction.

Repeat the structured review if corrections materially alter the implementation; request independent review when available.

Do not proceed to delivery with unresolved critical issues.

## 11. Commit and pull request

### Step 25 — Finalise the branch

Inspect the complete diff against `kubuntu`.

Verify no unrelated changes have entered the branch.

Use logically separated commits where practical, for example:

```text
feat(theme): integrate official Catppuccin KDE assets
feat(sddm): provision Catppuccin Mocha Peach greeter
refactor(panel): inherit system theme colours
feat(firefox): integrate Catppuccin theme and Stylus
feat(firefoxpwa): add Catppuccin Dark Reader integration
feat(theme): refine application and terminal accents
test(theme): cover theming and application preservation
docs(theme): document upstream sources and deployment
```

Push the branch and open a pull request targeting `kubuntu`.

Suggested PR title:

`feat: comprehensive Catppuccin Mocha Peach theming`

The PR description must include:

- Implementation summary.

- Application-by-application theming table.

- Official upstream sources.

- Dependency changes.

- SDDM safety considerations.

- Browser configuration instructions.

- Automated verification results.

- Final review findings, resolutions and whether review was independent.

- Manual acceptance checks still required.

- Known limitations.

- Rollback instructions.

Wait for GitHub Actions validation and report its actual status.

Do not merge the PR automatically.

## 12. Definition of done

The implementation is complete when:

- The feature branch exists.

- Official Catppuccin KDE assets are integrated.

- Official Catppuccin Mocha Peach SDDM assets are safely provisioned.

- Panel Colorizer follows the system colour scheme.

- Firefox uses the official Catppuccin theme where supported.

- Stylus is installed in Firefox.

- The supplied userstyles are reproducibly retrievable or available as a repository-managed import.

- Dark Reader is installed in Firefox and FirefoxPWA.

- Both browser runtimes have supported Mocha configuration with selection colour `#585b70`, or clearly documented first-run steps.

- Existing applications have been audited against official Catppuccin ports.

- Peach accents are used wherever supported.

- Obsidian remains application-managed.

- No existing application has been removed.

- Existing user data and configuration ownership are preserved.

- All three host configurations evaluate and build.

- The four-flavour evaluation matrix remains functional.

- Automated tests pass.

- Official upstream sources and implementation details are documented.

- Final structured review has been completed; independent review status is explicitly reported.

- Outstanding runtime verification is explicitly documented.

- A pull request is available for owner review.

End of implementation plan.
