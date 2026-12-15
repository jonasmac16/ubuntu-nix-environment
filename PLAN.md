
# PLAN.md — FirefoxPWA Stylus and Catppuccin Userstyles

## 1. Goal and implementation boundary

Implement FirefoxPWA support for the repository's existing Stylus extension and Catppuccin UserCSS export.

The intended result is:

- Stylus is installed declaratively into the separate FirefoxPWA Firefox runtime.
- The existing `home/applications/firefox/stylus/import.json` remains the single source of truth for the 136 Catppuccin UserCSS styles.
- The styles are imported manually into the FirefoxPWA-managed Stylus profile using the existing JSON export.
- Regular Firefox retains its existing Stylus installation and import workflow.
- Firefox and FirefoxPWA profiles and extension-owned data remain independent.
- Existing FirefoxPWA sites, profile identities, policies and runtime patches remain intact.

**Approved scope change:** the owner has explicitly dropped automatic import. A documented manual import through Stylus Manager is accepted for FirefoxPWA. Do not implement profile mutation, IndexedDB access, storage copying, or an automatic provisioning helper.

Planning and implementation on this feature branch are authorised. Applying the configuration to a live workstation, modifying a live browser profile, creating or migrating browser data, and merging the feature are not authorised by this plan.

## 2. Approved requirements

- Base branch: `kubuntu`.
- Feature branch: `feat/firefoxpwa-stylus`.
- Declarative installation of Stylus in FirefoxPWA is required.
- Automatic import is explicitly not required; a documented manual import is accepted.
- Update the existing Stylus README to document regular Firefox and FirefoxPWA.
- Reuse the existing import asset without creating a second copy.
- Retain independent storage for regular Firefox and FirefoxPWA.
- Preserve the existing six FirefoxPWA applications and their stable ULIDs and URLs.
- Preserve existing Dark Reader, uBlock Origin, Bitwarden and Tridactyl configuration.
- Keep FirefoxPWA's runtime separate from regular Firefox.
- Set `firefoxpwa.openOutOfScopeInDefaultBrowser` to `true` in the managed FirefoxPWA runtime.
- Keep `accounts.google.com` and `login.microsoftonline.com` on FirefoxPWA's comma-separated allowed-domains list so identity-provider redirects remain inside the PWA browser.
- Keep the change minimal and consistent with the Nix/Home Manager ownership model.


## 3. Repository findings

### 3.1 Existing regular Firefox Stylus configuration

- `home/applications/firefox/addons.nix` installs the Mozilla-signed Stylus extension from the AMO `styl-us` listing.
- The extension is currently installed using the AMO download URL ending in `/styl-us/latest.xpi`.
- The same module exposes `home/applications/firefox/stylus/import.json` at `~/.config/stylus/import.json`.
- `home/applications/firefox/stylus/README.md` documents a manual first-run import into regular Firefox and warns that Stylus owns its extension storage.
- `import.json` contains a settings record followed by 136 enabled Catppuccin UserCSS styles. The supplied selections are Latte for light mode, Mocha for dark mode and Peach for the accent.
- The export has automatic style updates enabled. It must remain unmodified and retain its original metadata and source code.

### 3.2 Existing FirefoxPWA implementation

- `home/applications/web-apps.nix` configures FirefoxPWA through Home Manager.
- The Nixpkgs FirefoxPWA package is separately wrapped using `pkgs.wrapFirefox`; it is not the regular Firefox executable/profile.
- The module builds `pwaPolicies`, writes a JSON policy file, and merges it into `$out/share/firefoxpwa/runtime/distribution/policies.json` during the runtime package build.
- `ExtensionSettings` already force-installs Dark Reader, uBlock Origin, Bitwarden and Tridactyl in the FirefoxPWA runtime.
- The module declares one FirefoxPWA profile containing six existing sites. Their profile and site ULIDs must not change.
- The FirefoxPWA runtime is also patched by `home/applications/patch-firefoxpwa-toolbar.py`. Preserve that patch and its ordering.

### 3.3 Runtime and profile separation

Upstream PWAsForFirefox documents its Linux user data under `${XDG_DATA_HOME:-$HOME/.local/share}/firefoxpwa/`, including separate runtime and profile directories. Its console guide explicitly states that web-app profiles are separate from normal Firefox profiles and do not share installed extensions, passwords or logins.

The FirefoxPWA configuration managed by Home Manager is written under `~/.local/share/firefoxpwa/config.json` when non-default settings are present. The actual Firefox profile path and lifecycle must be confirmed against the pinned package/runtime and a disposable test environment before any automatic provisioning mechanism is written.

Do not assume that the Home Manager profile ULID, the PWA site ULIDs, and the on-disk Firefox profile directory are interchangeable identifiers.

### 3.4 Stylus import and storage findings

- Stylus's upstream FAQ recommends exporting/importing styles through Stylus Manager.
- The manager documentation describes JSON import through its file picker or drag-and-drop.
- Stylus's Firefox storage documentation locates the extension's IndexedDB data below the browser profile's `storage/default/moz-extension+++` directory.
- These are extension-owned implementation details, not a documented system-administration API.
- No supported non-interactive JSON import command or API was identified during this investigation.

A direct IndexedDB writer, hand-crafted database, copied Firefox profile, or copied extension storage directory would couple deployment to private implementation details and extension UUID/profile mappings. It could corrupt user data or become incompatible after a Stylus update. Such approaches are explicitly out of scope unless Stylus upstream documents and supports a suitable interface.

### 3.5 Existing regression coverage

`scripts/test-browser-theming.py` currently checks:

- The 137-entry Stylus export structure and all 136 style records.
- Catppuccin author, MIT licensing, flavour/accent selections and upstream update URLs.
- Regular Firefox's Stylus AMO installation URL.
- FirefoxPWA's existing extension policy entries.
- All six FirefoxPWA site names and ULIDs.
- Other browser-theming invariants.

`scripts/check-static` already invokes this test. Extend the existing test rather than create a parallel browser-theming test framework.

Static tests can prove configuration shape and asset integrity. They cannot prove that FirefoxPWA installs and loads Stylus or that the imported styles are present in its live profile.

## 4. Files to modify

### Expected changes

1. `home/applications/web-apps.nix`
   - Add the Mozilla-signed Stylus extension to the existing FirefoxPWA `ExtensionSettings` map.
   - Use its verified AMO add-on ID and official `styl-us/latest.xpi` URL.
   - Set the FirefoxPWA out-of-scope navigation preference and allowed identity-provider domains through the runtime `Preferences` policy.
   - Preserve the existing policy merge, wrapper, runtime patch, profile and sites.

2. `home/applications/firefox/stylus/README.md`
   - Retain the regular Firefox import instructions.
   - Document the separate manual import into FirefoxPWA and the independence of the two browser profiles.
   - Include backup and recovery guidance.

3. `scripts/test-browser-theming.py`
   - Assert the FirefoxPWA Stylus policy entry, extension identifier and install source.
   - Assert all existing FirefoxPWA extension IDs, installation modes and URLs.
   - Assert all six PWA site names, URLs and ULIDs.
   - Verify the existing Stylus export's Git blob hash and its 136 styles.
   - Continue checking the regular Firefox installation and existing browser-theming invariants.

4. `docs/validation.md`
   - Document the additional static checks and the separate FirefoxPWA runtime acceptance test.
   - Distinguish CI results from tests requiring a disposable FirefoxPWA profile.

### Files that must remain unchanged

- `home/applications/firefox/stylus/import.json`: retain the owner's existing export byte-for-byte.
- `home/applications/firefox/addons.nix`: regular Firefox Stylus installation remains unchanged.
- `flake.lock`: do not update dependency pins.
- Existing FirefoxPWA site/profile ULIDs and site definitions.
- Existing toolbar patch implementation.

## 5. Step-by-step implementation

### Step 1 — Verify pinned runtime and extension identity

- Read the exact FirefoxPWA package source at the Nixpkgs revision in `flake.lock` (currently `0239e8531fa85b5e6c75eb4bac462c20a9aae230`).
- Confirm the embedded runtime path and the location/merging semantics of `distribution/policies.json`.
- Verify the Mozilla-signed Stylus AMO add-on ID: `{7a7a4a92-a2a0-41d1-9fd7-1e92480d612d}`.
- Keep the official AMO download/update source; do not introduce an unsigned build or mutable third-party mirror.

### Step 2 — Add declarative Stylus installation

- Add Stylus to `pwaPolicies.policies.ExtensionSettings` using `force_installed`, consistent with the existing managed FirefoxPWA extensions.
- Use the official AMO `styl-us/latest.xpi` install URL.
- Retain the existing policy merge and ensure no existing extension policy changes.
- Evaluate/build the FirefoxPWA package and inspect the generated distribution policy.

### Step 3 — Document manual import

- Keep `import.json` as the sole checked-in source of styles.
- Document how to import the file through Stylus Manager in regular Firefox and FirefoxPWA.
- Make clear that the import must be performed separately in each browser because their extension storage is independent.
- Include backup, recovery and update guidance.
- Do not add a profile-provisioning helper or write to Stylus-owned storage.

### Step 4 — Extend documentation and regression tests

- Update the Stylus README for both browser environments.
- Extend `scripts/test-browser-theming.py` to validate the Stylus policy and every existing FirefoxPWA extension policy.
- Assert all six PWA names, URLs and ULIDs.
- Verify the existing export remains byte-for-byte unchanged.
- Update `docs/validation.md` with static and disposable-runtime acceptance requirements.

### Step 5 — Format, evaluate and inspect

- Run the existing `scripts/check-static` suite in the repository's supported development environment.
- Run `treefmt --ci`.
- Evaluate/build all three Home Manager host configurations through the existing flake checks.
- Inspect the generated FirefoxPWA policy file and package output.
- Review the complete diff for unrelated changes, accidental lock updates, duplicated style assets, profile mutations or weakened tests.

### Step 6 — Runtime acceptance

- Use a disposable Kubuntu test environment, not a user's working profile.
- Verify Stylus is installed automatically in FirefoxPWA.
- Verify the AMO add-on ID and version from the browser's add-ons manager or runtime diagnostics.
- Manually import `~/.config/stylus/import.json` through Stylus Manager in the FirefoxPWA profile.
- Verify all 136 styles exist and are enabled, with Latte/Mocha/Peach selections and original update URLs.
- Verify styles apply on representative supported websites.
- Confirm regular Firefox's profile and installed styles remain independent and untouched.
- Confirm all six PWA applications still launch and existing extensions remain functional.
- Record graphical checks separately from CI results.

## 6. Verification and acceptance

### Static/CI acceptance

- Stylus is declared in FirefoxPWA's own runtime policy.
- The AMO add-on ID and installation source are validated.
- All existing FirefoxPWA extension IDs, installation modes and URLs remain present and unchanged.
- Existing PWA profile and all six site ULIDs, names and URLs remain unchanged.
- The FirefoxPWA toolbar patch remains present and is applied after the policy setup.
- The existing Stylus JSON export retains its original Git blob hash and contains exactly 136 Catppuccin styles.
- The regular Firefox Stylus installation and asset deployment remain unchanged.
- All existing static checks, formatters and Home Manager evaluations/builds pass.

### Disposable FirefoxPWA runtime acceptance

On a disposable Kubuntu test environment:

1. Start FirefoxPWA and verify Stylus is installed automatically.
2. Verify the add-on ID and extension version from Firefox's add-ons manager or runtime diagnostics.
3. Manually import the existing JSON through Stylus Manager.
4. Verify all 136 expected styles exist and are enabled, with Latte/Mocha/Peach selections and original update URLs.
5. Verify imported styles apply on representative supported websites.
6. Restart the PWA runtime and confirm the imported styles persist.
7. Confirm regular Firefox's profile and installed styles remain independent and untouched.
8. Confirm the six configured PWA applications still launch and the existing extensions remain functional.
9. Record all manual graphical checks separately from CI results.

### Final review gate

The feature is complete when declarative Stylus installation, documented manual import, static validation and disposable FirefoxPWA runtime acceptance have passed. Manual import is an intentional part of the approved feature scope; automatic provisioning is not claimed or implemented.

## 7. Upstream references

- PWAsForFirefox project: https://github.com/filips123/PWAsForFirefox
- PWAsForFirefox installation directories: https://pwasforfirefox.filips.si/resources/installation-directories/
- PWAsForFirefox console guide and profile separation: https://pwasforfirefox.filips.si/user-guide/console/
- PWAsForFirefox FAQ: https://pwasforfirefox.filips.si/help/faq/
- Home Manager FirefoxPWA module: https://github.com/nix-community/home-manager/blob/master/modules/programs/firefoxpwa.nix
- Home Manager extension installation discussion: https://github.com/nix-community/home-manager/issues/8538
- Stylus source: https://github.com/openstyles/stylus
- Stylus FAQ and storage/import guidance: https://github.com/openstyles/stylus/wiki/FAQ
- Stylus manager import guidance: https://github.com/openstyles/stylus/wiki/Manager
- Mozilla Firefox ExtensionSettings policy: https://firefox-admin-docs.mozilla.org/reference/policies/extensionsettings/
- Mozilla distribution add-on deployment: https://support.mozilla.org/en-US/kb/deploying-firefox-with-extensions
- Stylus AMO listing: https://addons.mozilla.org/firefox/addon/styl-us/


