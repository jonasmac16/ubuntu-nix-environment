# PLAN.md — Firefox blank new tabs and colour ownership

## 1. Scope and execution gate

Owner-approved planning specification, 10 December 2026. Planning only: do not implement, deploy, or open an implementation PR until separately authorised.

- Base: kubuntu, investigated at bb317152b40559a951c903f951be144324b49c1e.
- Feature branch: feat/firefox-newtab-color-cleanup.
- Targets: workstation-orcrb, laptop-xps, laptop-xps-2in1.
- This plan replaces the previous KRunner plan on the feature branch only.
- Follow AGENTS.md. Preserve existing profiles, application-owned writable state, pinned dependencies and Kubuntu runtime ownership.

## 2. Approved behaviour

- Ctrl+T and Tridactyl new-tab actions without an explicit URL open a visually blank page (about:blank destination); retain Tridactyl and native messaging. A native Firefox Home page is not requested.
- Firefox Color is the sole repository-designated browser palette authority. Remove local Catppuccin palette substitution and hardcoded browser colour overrides, including Peach focus/active-tab accents and internal-page colour/selection overrides.
- Preserve Cascade layout, spacing, toolbar placement, tab behaviour and security/permission indicators. Preserve Firefox homepage, shutdown privacy policies, extension installation, Zotero and independent FirefoxPWA configuration.
- Firefox theme selection is intentionally independent of desktop Catppuccin flavour. Firefox Color remains a user-managed first-run theme selection; do not inject extension storage.

## 3. Evidence and upstream gates

Read home/applications/firefox/{customization.nix,addons.nix,default.nix,tridactylrc,userChrome.css,userContent.css}, cascade/README.md and cascade/install.py, scripts/test-browser-theming.py, scripts/test-firefox-profile.py, docs/catppuccin-theming.md and docs/application-modules.md.

The managed tridactylrc contains comments only. addons.nix installs signed AMO Tridactyl and Firefox Color and exposes tridactyl-native. customization.nix sets NewTabPage=false and a locked about:blank homepage; these do not explicitly set Tridactyl's destination. The exact reason the live profile cannot change the destination is not yet established.

The initial let block imports the desktop palette and defines flavor, palettes, palette, colorNames, themeCss and colorScheme. These are active consumers of both local CSS files, not dead code. userChrome.css already delegates its general palette to Firefox Color but adds Peach accents; userContent.css forces colours and color-scheme on about: pages. Firefox Color was added in commit 167656732b5bd959e6d1d6b72866c03b6b04443b.

Before editing, verify installed Firefox and Tridactyl versions, the signed AMO extension's manifest and new-tab setting semantics against matching upstream source (https://github.com/tridactyl/tridactyl and https://github.com/tridactyl/tridactyl/blob/master/src/static/newtab.md). Verify Mozilla policy semantics at https://mozilla.github.io/policy-templates/ and Firefox Color capabilities at https://github.com/mozilla/FirefoxColor and https://github.com/catppuccin/firefox. Record versions and source references. AMO extensions update independently of the flake. Do not assume Firefox Color can theme every internal page or that a blank destination is identical to removing the extension's manifest override.

## 4. Implementation

### A. Tridactyl

1. Add a documented active line `set newtab about:blank` to home/applications/firefox/tridactylrc, subject to the version-sensitive gate above. Keep existing mappings and native messaging.
2. Confirm the managed file is linked at ~/.config/tridactyl/tridactylrc. Verify :native and :source on a disposable or authorised existing profile. Determine whether explicit sourcing is needed after first install or updates; document it accurately rather than claiming Home Manager automatically loads extension state.
3. Test Ctrl+T, browser new-tab button, Tridactyl :tabopen without arguments and default new-tab mapping. Explicit URL opens must still work. Check effective setting, actual destination and absence of visible Tridactyl landing page. Test after restart and repeat activation. Confirm the user can change the setting through supported Tridactyl commands; document whether sourcing the managed rc restores the declarative default.
4. Preserve NewTabPage=false and locked homepage policies initially. Inspect about:policies and isolate policy/extension interactions in a disposable profile if behaviour fails. If the signed extension cannot reliably provide the approved blank behaviour, report the blocker and seek approval before changing policy, switching extension builds, patching manifests or introducing profile manipulation.

### B. Colour ownership and Cascade

1. Remove flavor, palettes, palette, colorNames, themeCss and colorScheme from customization.nix; retain cfg and all unrelated options/activation logic.
2. Concatenate the same five pinned Cascade layout includes in the same order with a direct builtins.readFile of local userChrome.css. Read userContent.css directly. Keep the existing two-file managed linking contract, with a comment-only userContent.css if no non-colour rules remain.
3. Remove hardcoded Peach variable and active-tab label and URL-bar focus colour/box-shadow overrides from local userChrome.css. Preserve native focus visibility; do not suppress Firefox's native focus indication. Retain theme-derived variables required by Cascade layout or native styling and zero toolbar darkening. Inspect included CSS for colour overrides; distinguish structural/native theme references and transparent layout treatments from independent palette assignments. Do not edit vendored upstream files or their checksums without separate justification.
4. Remove forced color-scheme, internal page background/text/button and selection palette rules from userContent.css. Allow Firefox and the active theme to determine supported colours. Native fallback colours on unsupported surfaces are acceptable; do not introduce a second palette.
5. Keep legacy stylesheet preference, cascade.enable, profilePath, existing safe installer behaviour and Firefox Color AMO installation. Do not generate profiles.ini or user.js, replace foreign CSS, change shared desktop palette, alter Stylus/Dark Reader website styles or touch FirefoxPWA.

## 5. Regression checks

- Update scripts/test-browser-theming.py: assert the active Tridactyl setting, preservation of native messaging and AMO extensions, absence of legacy palette substitution and local forced colours, direct CSS reads, retained layout/security indicators and unchanged homepage/privacy policies. Replace obsolete Peach and Surface 2 assertions, not unrelated tests.
- Inspect scripts/test-firefox-profile.py and cascade/install.py; retain coverage for safe discovery, conflicts, idempotence and removal of owned links. Check scripts/check-static, scripts/check, flake.nix and CI for other affected assertions. Prefer evaluated configuration checks where feasible rather than relying exclusively on source text.
- Run applicable Python regression tests, repository formatting (nix fmt), ./scripts/check and nix flake check according to repository workflow. Evaluate all three hosts and existing four-flavour matrix; verify generated Firefox CSS is independent of desktop flavour, no lock changes and no unrelated diff. Record actual commands/results and unrelated baseline failures separately.
- On authorised Kubuntu host or VM: save generation and relevant profile settings, close Firefox, apply using ./scripts/apply "$(hostname -s)" --home-only after prerequisites are provisioned, restart Firefox. Verify about:policies, :native, :source, blank tab paths, explicit URL opens, navigation/hints, extension access, Firefox Color theme selection/persistence, native focus visibility, internal-page readability, Cascade layout at narrow/wide widths and unchanged Zotero/PWA behaviour. Test restart and repeat apply. Use disposable data for shutdown privacy checks. Do not claim graphical acceptance from CI.

## 6. Documentation and migration

Update docs/application-modules.md (including stale profile registration/user.js descriptions in the affected Firefox section), docs/catppuccin-theming.md and cascade/README.md. Explain Firefox Color first-run selection, independent desktop flavour, native fallback colours, Tridactyl sourcing and distinction between blank destination and removal of manifest override. Document version evidence, limitations and live checks. Preserve unrelated documentation.

Before activation back up existing rc and affected CSS/profile settings outside Git; never copy credentials or whole profile databases into the repository. Preserve existing Firefox Color selection and extension storage. Do not reset profiles to resolve stale state.

## 7. Rollback and delivery

Restore previous Home Manager generation with Firefox closed; restart and verify CSS links and policy state. Restore the prior Tridactyl newtab value using the verified supported command or reset mechanism (removing a line from rc alone may not undo persisted extension state). Restore only affected user settings and backed-up CSS if necessary. If removing Cascade links, follow its documented disable/apply procedure. Do not delete profiles or extension databases.

After separate implementation approval, make scoped commits on this branch, review the diff against kubuntu and this plan, run applicable checks and report unrun checks. Open an implementation PR targeting kubuntu only after implementation and initial validation; do not merge or deploy without approval.

Definition of done: blank new tabs on all requested paths, retained Tridactyl functionality, Firefox Color as sole designated browser palette authority, no legacy local palette overrides, Cascade layout and privacy/profile ownership preserved, tests and documentation updated, live acceptance and rollback evidence recorded or explicitly pending. Planning delivery consists solely of this PLAN.md replacement.
