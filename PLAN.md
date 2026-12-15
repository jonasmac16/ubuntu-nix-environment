# PLAN.md — FirefoxPWA Stylus and Catppuccin Userstyles

## 1. Goal and implementation gate

Implement FirefoxPWA support for the repository's existing Stylus extension and the existing Catppuccin UserCSS export.

The intended result is:

- Stylus is installed declaratively into the separate FirefoxPWA Firefox runtime.
- The existing `home/applications/firefox/stylus/import.json` remains the single source of truth for the 136 Catppuccin UserCSS styles.
- Those styles are provisioned automatically into the FirefoxPWA-managed Stylus profile, without requiring the user to open Stylus Manager or import the file manually.
- Regular Firefox continues to use its existing Stylus installation and its existing import workflow.
- The Firefox and FirefoxPWA profiles remain independent. No extension-owned data is shared between the two browser environments.
- Existing FirefoxPWA sites, profile identities, policies and runtime patches remain intact.

**Mandatory feasibility gate:** upstream Stylus documentation describes importing JSON through the extension manager (file selection or drag-and-drop). The investigation did not find a documented CLI, supported import API, or supported unattended profile-provisioning interface. Stylus stores installed styles in extension-owned browser storage (Firefox IndexedDB). Therefore automatic import is a requirement to investigate and prove, not a capability that may be assumed.

Before implementing any profile mutation, establish a supported, reproducible, idempotent mechanism to import the existing JSON into the FirefoxPWA profile. Do not reverse-engineer or write Stylus's IndexedDB directly, copy extension storage from regular Firefox, or overwrite FirefoxPWA profile data. If no supported automatic mechanism can be demonstrated, stop at the feasibility gate and report the blocker for a decision. Do not silently downgrade the agreed requirement to manual import.

Planning and implementation on this feature branch are authorised. Applying the configuration to a live workstation, modifying a live browser profile, creating or migrating browser data, and merging the feature are not authorised by this plan.

## 2. Approved requirements

- Base branch: `kubuntu`.
- Feature branch: `feat/firefoxpwa-stylus`.
- Declarative installation of Stylus in FirefoxPWA is required.
- Automatic import/provisioning of styles from the existing JSON export is required.
- Update the existing Stylus README to document regular Firefox and FirefoxPWA.
- Reuse the existing import asset without creating a second copy.
- Retain independent storage for regular Firefox and FirefoxPWA.
- Preserve the existing six FirefoxPWA applications and their stable ULIDs.
- Preserve existing Dark Reader, uBlock Origin, Bitwarden and Tridactyl configuration.
- Keep FirefoxPWA's runtime separate from regular Firefox.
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
   - Add the verified Stylus extension to the existing FirefoxPWA `ExtensionSettings` map.
   - Use the correct Mozilla Add-ons listing/install URL and verified add-on ID.
   - Preserve the existing policy merge, wrapper, runtime patch, profile and sites.
   - Do not introduce a second Firefox runtime or a regular-Firefox profile dependency.

2. `home/applications/firefox/stylus/README.md`
   - Retain the regular Firefox instructions.
   - Add FirefoxPWA-specific behaviour, profile independence, automatic provisioning outcome, and recovery/backup guidance.
   - Document any unavoidable first-run boundary honestly; do not describe a manual import as automatic.

3. `scripts/test-browser-theming.py`
   - Assert the FirefoxPWA Stylus policy entry and the correct extension identifier/install source.
   - Continue checking the existing export, regular Firefox add-on and all six PWA site identities.
   - If a supported provisioning mechanism is established, validate its source asset, profile targeting, idempotence safeguards and non-destructive behaviour.
   - Do not make static tests assert that a live extension has loaded.

4. `docs/validation.md`
   - Document the new static coverage and the separate FirefoxPWA runtime/profile acceptance tests.
   - Distinguish CI results from tests that require a real FirefoxPWA runtime and disposable profile.

### Conditional files

5. A narrowly scoped provisioning helper under `scripts/` or `home/applications/` may be added only if the feasibility gate identifies a supported Stylus import/provisioning interface.
   - Its interface, profile discovery, activation point, locking and rollback behaviour must be documented before use.
   - It must not write to a live Firefox profile while Firefox is running.
   - It must not overwrite existing styles, customisations or unrelated extension data.
   - It must be one-time or otherwise demonstrably idempotent, with a durable success marker written only after successful import.
   - It must preserve a recoverable backup before any mutation.
   - It must target only the intended FirefoxPWA profile(s), never the regular Firefox profile.
   - It must fail visibly and safely when the profile is absent, ambiguous, locked or incompatible.

### Files that must remain unchanged

- `home/applications/firefox/stylus/import.json`: retain the owner's existing export byte-for-byte.
- `home/applications/firefox/addons.nix`: regular Firefox Stylus installation remains unchanged.
- `flake.lock`: do not update dependency pins.
- Existing FirefoxPWA site/profile ULIDs and site definitions.
- Existing toolbar patch implementation unless a verified compatibility issue requires a separately approved change.

## 5. Step-by-step implementation

### Step 1 — Verify pinned runtime and extension identity

- Read the exact FirefoxPWA package source at the Nixpkgs revision in `flake.lock` (currently `0239e8531fa85b5e6c75eb4bac462c20a9aae230`).
- Confirm the output path of the wrapped runtime and the location/merging semantics of `distribution/policies.json`.
- Confirm that the policy file is read by the actual FirefoxPWA runtime and applies to the profiles it creates.
- Verify the Stylus AMO add-on ID from the signed XPI metadata, not from a guessed identifier.
- Keep the official AMO download/update source. Do not introduce an unsigned build or a mutable third-party mirror.

### Step 2 — Add declarative Stylus installation

- Add Stylus to `pwaPolicies.policies.ExtensionSettings` using the same structure as existing PWA extensions.
- Prefer `force_installed` only if it matches the intended management behaviour and is verified in the runtime; otherwise document the selected installation mode and rationale.
- Retain the existing policy merge with any policy already supplied by Nixpkgs.
- Ensure the policy does not change the installation or update policy of other extensions.
- Build/evaluate the FirefoxPWA package and inspect the generated `distribution/policies.json`.

### Step 3 — Prove or reject automatic Stylus data provisioning

This is the critical step and must be completed before implementing a helper or claiming the requested feature is complete.

- Inspect upstream Stylus source and documentation for an officially supported programmatic import interface, startup import mechanism, or declarative profile-seeding contract.
- Inspect the pinned FirefoxPWA runtime's actual profile creation behaviour in a disposable environment. Record how the profile is created, how its storage is keyed, and when extensions first initialise their storage.
- Evaluate whether a supported mechanism can consume the existing JSON export in the FirefoxPWA profile without UI interaction.
- If a candidate mechanism exists, prototype it only in a disposable FirefoxPWA profile. Verify import completion, all 136 entries, enabled state, flavour/accent selections, update metadata and recovery after interruption.
- Test repeated Home Manager activation and repeated runtime start. A second run must not duplicate entries, overwrite user edits, or reset unrelated Stylus settings.
- Verify behaviour when the profile does not exist yet, when Stylus has not finished its first startup, and when FirefoxPWA is running.
- If the only candidate requires direct writes to Stylus IndexedDB, copying another Firefox profile's extension storage, undocumented extension internals, or simulating privileged browser UI, reject it.
- If no supported automatic method remains, stop and report that the automatic-import requirement is blocked by the upstream interface. Do not add a manual fallback without the owner's approval.

### Step 4 — Implement the supported automatic mechanism, if Step 3 passes

- Keep `import.json` as the sole checked-in source of the styles.
- Implement the smallest supported provisioning mechanism and document its exact lifecycle.
- Make it narrowly target the FirefoxPWA-managed profile and independent of regular Firefox.
- Preserve user data and existing styles. Back up before mutation where the supported interface performs a write.
- Ensure provisioning is safe on first creation and repeated activation.
- Surface failures clearly; do not use `|| true`, silent skips, or false success markers.
- If the mechanism is a Home Manager activation action, account for the fact that the FirefoxPWA profile may not exist at activation time. Do not create or initialise user browser profiles merely as a side effect of building a Nix generation.

### Step 5 — Extend documentation and regression tests

- Update the Stylus README with both browser workflows and their separate storage locations.
- Explain whether FirefoxPWA import is performed at profile creation, activation, or another supported event.
- Document backup, recovery and the effect of future style updates.
- Extend `scripts/test-browser-theming.py` for the new policy and any helper invariants.
- Add checks that the JSON export has not been duplicated or modified.
- Update `docs/validation.md` with static and runtime acceptance requirements.

### Step 6 — Format, evaluate and inspect

- Run the existing `scripts/check-static` suite in the repository's supported development environment.
- Run `treefmt --ci` (or the repository's equivalent formatter check).
- Evaluate/build all three Home Manager host configurations through the existing flake checks.
- Inspect the generated FirefoxPWA policy file and package output.
- Review the complete diff for unrelated changes, accidental lock updates, duplicated style assets, profile mutations or weakened tests.
- If Step 3 fails, do not proceed beyond the safe declarative-installation proof without owner approval; report the blocker and exact evidence.

## 6. Verification and acceptance

### Static/CI acceptance

- Stylus is declared in FirefoxPWA's own runtime policy.
- The AMO add-on ID and installation source are validated.
- Existing extension policy entries remain present and unchanged.
- Existing PWA profile and all six site ULIDs/names/URLs remain unchanged.
- The FirefoxPWA toolbar patch remains present and is applied after the policy setup.
- The existing Stylus JSON export still contains exactly 136 Catppuccin styles and is byte-for-byte unchanged.
- The regular Firefox Stylus installation and asset deployment remain unchanged.
- Any automatic provisioning code has tests for safe target selection, one-time/idempotent behaviour, error propagation and backup/rollback.
- All existing static checks, formatters and Home Manager evaluations/builds pass.

### Disposable FirefoxPWA runtime acceptance

On a disposable Kubuntu test environment, not a user's working profile:

1. Start from a fresh FirefoxPWA runtime/profile and verify Stylus is installed automatically.
2. Verify the add-on ID and extension version from Firefox's add-on manager or runtime diagnostics.
3. Verify the automatic import mechanism runs without opening Stylus Manager or selecting a file.
4. Verify all 136 expected styles exist and are enabled, with Latte/Mocha/Peach selections and original update URLs.
5. Verify imported styles apply on representative supported websites.
6. Restart the PWA runtime and repeat Home Manager activation. Confirm no duplicate styles, unwanted resets or data loss.
7. Confirm regular Firefox's profile and installed styles are untouched.
8. Confirm the six configured PWA applications still launch and the existing extensions remain functional.
9. Test missing, locked and partially initialised profiles; provisioning must fail safely and permit recovery.
10. Record all manual graphical checks separately from CI results.

### Final review gate

The feature is complete only when both declarative extension installation and automatic import have passed their respective acceptance tests. A policy entry alone is not completion.

If upstream does not expose a supported method for automatic import, report the exact limitation and stop. The user must explicitly approve a different requirement (for example, a documented one-time manual import) before the plan or implementation is changed to use it.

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

