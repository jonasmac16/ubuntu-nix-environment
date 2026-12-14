# PLAN.md — LibreOffice, Zotero and German/British English language support

## 1. Scope and execution gate

Implementation plan for branch `feat/libreoffice-zotero-language-support`, based on `kubuntu` at commit `dff39965298017f6abff363e1f81754307974568` (10 December 2026).

Planning approved. This file replaces the existing root `PLAN.md` only on this feature branch. The existing `kubuntu` branch and its BMRC SSH plan remain unchanged.

Implementation on this feature branch has been authorised. This does not authorise deployment to a live host, mutation of user application profiles, creation or migration of user data, or merging the feature. Those actions remain outside this implementation.

### Approved requirements

- Install the LibreOffice suite on all three configured hosts: `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1`.
- Provide German (Germany, `de_DE`) and British English (`en_GB`) spelling and grammar support.
- Use the British English `-ize` dictionary variant (Oxford-style spelling: `organize`, `realize`, `specialize`).
- Use a local/offline grammar checker; do not require document text to be sent to a remote service.
- Integrate the existing Zotero desktop installation with LibreOffice Writer. The user accepts a one-time manual installation of Zotero's word-processor integration.
- Apply the upstream Catppuccin LibreOffice application-colour scheme and palette using the selected desktop flavour and Peach accent, preserving existing user preferences.
- Investigate NixGL, but add a graphical wrapper only if tests on the real Kubuntu hosts demonstrate that LibreOffice needs it.
- Keep Kubuntu's Plasma, Qt, Mesa/OpenGL and system graphics stack distro-owned.

### Explicit non-goals

- Do not replace Zotero, migrate its database, relocate its profile, attachments or storage, or change sync credentials.
- Do not install LibreOffice through APT or introduce a duplicate installation.
- Do not enable Home Manager's generic Linux GPU integration or inject Nix-built Qt/KDE/Plasma libraries into the Kubuntu session.
- Do not force-replace LibreOffice's `registrymodifications.xcu` or otherwise take ownership of all user preferences.
- Do not install a remote grammar service, configure telemetry, or upload document content.
- Do not modify the existing workspace layouts unless live testing identifies an actual window-class mismatch.

## 2. Repository findings

The feature is consistent with the existing architecture and largely fills an application gap already reflected in desktop configuration.

### Existing ownership and module structure

- `AGENTS.md` assigns independent user applications to Nix/Home Manager and the OS, Plasma, Qt and graphics stack to Kubuntu.
- `home/common.nix` imports `home/applications/` for every host.
- `home/applications/default.nix` explicitly imports the shared application modules.
- `home/applications/productivity.nix` currently installs Bitwarden, GIMP, Inkscape, PDFpc and yEd, and enables Obsidian and OneDrive.
- `home/applications/firefox/default.nix` already installs `pkgs.zotero`. It also explicitly preserves the Zotero profile and writable state.
- `home/profiles/research.nix` is imported by `workstation-orcrb` and `laptop-xps`. The 2-in-1 imports the laptop profile but not the research profile.
- `home/desktop/kwin/workspace-profiles.nix` already puts LibreOffice in the Writing/Work desktop for all three profile variants.
- `home/desktop/kwin/workspace-applications.nix` already recognises LibreOffice Writer, Calc, Impress, Draw, Base and Math window classes.

Therefore, implement LibreOffice as a shared application. The current workspace configuration need not be changed simply to make the application appear there.

### Pinned dependencies inspected

The repository's locked Nixpkgs revision is:

`0239e8531fa85b5e6c75eb4bac462c20a9aae230`

The locked Home Manager revision is:

`b477e688fdb29844e805cc87dd2417875fbdb853`

The pinned Home Manager source contains a native `programs.libreoffice` module with `enable`, `package` and `settings` options. The pinned Nixpkgs LibreOffice recipe supports a Qt build, has Java support enabled by default, and includes German and British English language-pack locales in its default language list.

The pinned Nixpkgs Hunspell dictionary set contains:

- `hunspellDicts.de_DE`
- `hunspellDicts.en_GB-ize`

The `en_GB-ize` dictionary installs the standard `en_GB` dictionary filename and is the intended British English default. Do not also install `en_GB-ise`; that would introduce competing spelling conventions for the same locale.

These are pinned-source findings, not a claim that the resulting application has been tested on a host.

## 3. Proposed implementation

### A. Shared LibreOffice application module

Create `home/applications/libreoffice.nix` and import it from `home/applications/default.nix`.

Prefer the native Home Manager module:

- Enable `programs.libreoffice`.
- Explicitly select `pkgs.libreoffice-qt` for Kubuntu Plasma integration.
- Keep the package's standard German and British English language resources. Override the package's `langs` only if evaluation or closure inspection demonstrates that the required resources are otherwise missing.
- Add `pkgs.hunspellDicts.de_DE` and `pkgs.hunspellDicts.en_GB-ize` to the user profile.
- Include hyphenation resources for German and British English only if the pinned package set has suitable dictionaries and the application test demonstrates that they are needed for the requested language experience. Hyphenation is supplementary; it does not replace Hunspell spelling dictionaries.
- Do not add `programs.libreoffice.settings` for this feature. That option generates a forced replacement of `registrymodifications.xcu`; preserving user-owned LibreOffice preferences is safer than taking over the whole file.

Use the same shared module on all three hosts. Do not place LibreOffice only in `research.nix`, because the user approved installation on the 2-in-1 as well.

For Catppuccin integration, vendor the upstream Peach-accent `.soc`
palette and `.xcu` application-colour fragment for all four flavours at a
fixed upstream commit. Stage only the currently selected desktop flavour.
Do not use the upstream installer script because it rewrites
`registrymodifications.xcu`. Instead stage an explicit user-invoked helper
that validates the existing registry, backs it up, and appends only the
selected theme item. Require LibreOffice to be closed during this operation;
do not mutate the profile from Home Manager activation.

### B. Spell checking

Install the pinned Hunspell dictionaries:

| Language | Package | Locale / spelling |
|---|---|---|
| German (Germany) | `pkgs.hunspellDicts.de_DE` | `de_DE` |
| English (United Kingdom) | `pkgs.hunspellDicts.en_GB-ize` | `en_GB`, `-ize` convention |

Acceptance requires more than the packages appearing in the profile:

1. LibreOffice must discover both dictionaries.
2. Writer must allow German and English (UK) to be selected for text and paragraph language.
3. A known German misspelling and a known British-English misspelling must be flagged.
4. Representative `-ize` spellings must be accepted, and the conflicting `-ise` variant must not silently become the selected default.
5. The selected language must survive closing and reopening a document.

The document language should not be globally forced to English or German. Existing document metadata and per-paragraph language choices must remain usable.

### C. Local grammar checker: WritingTool / LanguageTool

WritingTool 26.10 is the selected local/offline grammar-checking
extension. Upstream documentation reviewed on 14 December 2026 states
Java 17+ and LibreOffice 24.2+ requirements. The pinned LibreOffice package
satisfies the documented LibreOffice minimum and its Nixpkgs build enables
Java support by default. Upstream describes local checking as the default,
with no network connection or document-text exchange required.

The fixed official release URL is
`https://writingtool.org/writingtool/releases/WritingTool-26.10.oxt`.
The SHA-256 supplied for this artifact is
`22002f803654856f78e16e72b18905e32f92184d83db3a08f7557b496de29eae`.
It is pinned in `pkgs.fetchurl`, which verifies the downloaded bytes during
the Nix build and fails on a mismatch. The 234 MB extension is staged at
`~/.local/share/writingtool/WritingTool-26.10.oxt` for a one-time, user-scoped
installation through LibreOffice **Tools → Extension Manager → Add**.
Choose user installation, not system-wide installation. Home Manager does
not automatically register the extension, modify
`registrymodifications.xcu`, or mutate the existing LibreOffice profile.

No remote LanguageTool endpoint or cloud service is configured. Upstream
LanguageTool currently lists English (GB) and German (Germany) as supported
languages. Still outstanding on the actual host: confirm the effective Java
17+ runtime, that both locale rule modules are bundled and available, that
grammar checking continues to work with network access disabled, and that
no document text is sent to a remote service. These are runtime acceptance
tests; package presence alone is not proof of working offline grammar
checking. Remove the user-installed extension through Extension Manager;
removing its Nix package only removes the staged artifact.

### D. Java runtime and Zotero compatibility

The pinned Nixpkgs LibreOffice recipe defaults to Java support being enabled. Preserve that unless testing proves a justified alternative.

Zotero's LibreOffice integration requires a working Java runtime for its word-processor connection. Verify the effective Java runtime visible to LibreOffice and Zotero on the target systems. Do not add a second JDK or broadly alter `JAVA_HOME` until the existing package runtimes have been inspected.

After LibreOffice is installed, the user performs the one-time Zotero setup:

1. Open Zotero.
2. Navigate to **Settings → Cite → Word Processors**.
3. Select **Install LibreOffice Add-in** (or reinstall if the add-in is already present but broken).
4. Restart LibreOffice Writer.
5. Verify that the Zotero toolbar/menu appears and can insert a citation and bibliography.

If Zotero reports that LibreOffice cannot be found, inspect the actual executable and package layout before proposing a compatibility symlink or wrapper. Do not modify Zotero's database or application profile to work around a path problem without a separate review.

The manual procedure is documented by Zotero: https://www.zotero.org/support/word_processor_plugin_manual_installation

### E. Graphical runtime and NixGL decision

The current repository deliberately disables:

```nix
targets.genericLinux.gpu.enable = false;
```

Kubuntu owns Mesa and the display stack. `docs/validation.md` already records that Nix applications requiring direct GL must be exercised on the real Kubuntu environment; a separately reviewed NixGL decision is a contingency, not the default.

Do not enable generic GPU integration, introduce a global wrapper, or add a NixGL flake input pre-emptively.

Use this decision sequence:

1. Build and launch the unwrapped `pkgs.libreoffice-qt` package on each host.
2. Exercise Writer, Calc and Impress, including document rendering, scrolling, zoom, font rendering, image display, menus and PDF export/preview.
3. Inspect application logs and terminal output for OpenGL, GLX, EGL, Vulkan, driver, missing-library and Qt platform-plugin errors.
4. Test the actual session type (Kubuntu Plasma Wayland) and note any XWayland behaviour used by the package.
5. Record results independently for `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1`; do not infer one machine's GPU compatibility from another.
6. If the unwrapped package works, explicitly record that NixGL is not required for this application on that host.
7. If it fails for a graphics-driver interoperability reason, reproduce the issue and test a narrowly scoped per-application NixGL wrapper. Verify that it uses the host's supported driver interface and does not inject Nix Qt/KDE libraries into Plasma.
8. Add a wrapper only for hosts where a repeatable failure is fixed by it. Keep an unwrapped path available for comparison and rollback.

A missing library, font, Java runtime, Qt plugin or wrong package configuration is not by itself evidence that NixGL is needed. Diagnose the failure category before changing graphics integration.

NixGL project: https://github.com/nix-community/nixGL

### F. Documentation

Update `docs/application-modules.md` to describe:

- Shared LibreOffice installation and the three-host scope.
- German `de_DE` and British English `en_GB` `-ize` spelling support.
- Local WritingTool/LanguageTool grammar checking and its offline/privacy boundary.
- The manual Zotero Writer add-in installation and its Java dependency.
- The Catppuccin flavour selection, the one-time user-invoked theme merge and preference-preservation behaviour.
- The fact that no NixGL wrapper is included unless host tests justify one.
- Which checks are build-time and which require a real graphical session.

Only document runtime outcomes after the tests have actually been performed.

## 4. Files expected to change

Expected implementation scope:

| File | Intended change |
|---|---|
| `home/applications/libreoffice.nix` | Shared LibreOffice Qt package, Hunspell dictionaries, pinned WritingTool staging and selected Catppuccin assets |
| `home/applications/default.nix` | Import the new shared module |
| `scripts/test-libreoffice.py` | New static regression checks for package and language configuration, and safeguards against unapproved graphics integration |
| `scripts/check-static` | Run the new regression test |
| `docs/application-modules.md` | Document setup, language support, Zotero and validation |
| `home/applications/libreoffice-theme/` | Upstream Catppuccin Peach palette and application-colour assets for four flavours, plus MIT licence |
| `scripts/apply-libreoffice-theme.py` | Explicit user-invoked, backup-first and idempotent registry-fragment merger |

Conditional changes, only if required by evidence:

| File | Condition |
|---|---|
| `flake.nix`, `flake.lock` | Only if a reviewed, pinned source or package input is required for the grammar extension or a proven NixGL solution |
| `home/hosts/*.nix` | Only if a real host demonstrates a host-specific graphics workaround is necessary |
| `home/desktop/kwin/workspace-applications.nix` | Only if the live LibreOffice window class differs from the already configured aliases |

Do not change `home/applications/firefox/default.nix`, Zotero profile data, the workspace profiles, the system APT manifests or the generic GPU setting unless a specific verified requirement makes a change necessary.

## 5. Validation and acceptance

### Static and build-time checks

Run the repository's normal validation path:

1. Run `scripts/check-static`; it invokes `scripts/test-libreoffice.py`, which also exercises the Catppuccin profile merger against a temporary LibreOffice profile and checks preservation, backup creation and idempotence.
2. Run `nix fmt -- --ci`.
3. Run `nix flake check` (or the repository's `scripts/check`, which invokes the appropriate checks).
4. Evaluate and build all three Home Manager host configurations.
5. Inspect the resulting profile/closure for the LibreOffice Qt package, Java support, both Hunspell dictionaries, the pinned grammar extension and the staged Catppuccin assets.
6. Confirm the application is present on all three host configurations.
7. Confirm that no unexpected NixGL package, generic GPU setup, Nix Plasma session, Qt/KDE injection or unrelated package source has been introduced.
8. Inspect the complete diff and confirm the lock file changes only if a new, justified pinned dependency is actually needed.

Static tests should assert the intended configuration and package selections, not parse arbitrary source formatting. Nix evaluation/build is authoritative for option and package validity.

### Live host checks

These checks must be performed in real Kubuntu Plasma Wayland sessions. Generic GitHub CI must not be described as having validated GUI runtime behaviour.

On **each of the three hosts**:

- Launch LibreOffice from the application launcher and by opening a document.
- Verify Writer, Calc and Impress start without terminal errors or missing-library warnings.
- Open and save ODT, DOCX and XLSX test documents; reopen them and check for data/layout corruption.
- Verify fonts, images, tables, formulas, charts, print preview and PDF export.
- Verify German and British English spell dictionaries and language selection.
- Verify local grammar checking for German and English (UK), with network access disabled during the test. Confirm no document text is sent to a remote service.
- Verify Java is detected and the WritingTool/LanguageTool extension loads.
- Verify Zotero can insert a citation and bibliography in Writer, and that citation refresh works after reopening the document.
- Verify window placement and existing Writing/Work virtual desktop behaviour.
- Record the unwrapped graphics result. If any failure occurs, classify it before testing a per-app NixGL wrapper.

### Acceptance criteria

The feature is complete only when:

- All three Home Manager configurations build successfully and contain LibreOffice.
- German `de_DE` and British English `en_GB` `-ize` spell checking work in Writer.
- German and British English grammar checking works locally/offline.
- The Zotero Writer add-in works after the user's one-time installation.
- LibreOffice's user profile and preferences remain writable and are not wholesale overwritten by Home Manager.
- Normal GUI use, file dialogs, rendering and document workflows work in real Kubuntu sessions.
- A written per-host NixGL result exists. If no host needs a wrapper, none is added. If a host needs one, only the evidence-backed scoped wrapper is included.
- Documentation distinguishes completed build checks from unperformed or failed live tests.

## 6. Rollback and user-data safety

- Roll back declarative application configuration by reverting the feature commit or switching to the previous Home Manager generation.
- Do not delete `~/.config/libreoffice`, LibreOffice user extensions, document files or Zotero profile data as part of rollback.
- Removing the Nix package does not necessarily remove extensions already registered in the user's LibreOffice profile. Document any manual cleanup separately and leave user data untouched by default.
- A Zotero extension installed through Zotero's UI remains user-managed; its removal/reinstallation is performed through Zotero's supported interface.
- If a grammar extension or Java change causes instability, disable/remove that extension through LibreOffice's Extension Manager and restore the previous runtime configuration.
- If a NixGL wrapper is tested and rejected, retain the unwrapped package configuration and revert only the wrapper-related change.

## 7. External references

Repository-pinned sources:

- Nixpkgs LibreOffice recipe (locked revision): https://github.com/NixOS/nixpkgs/blob/0239e8531fa85b5e6c75eb4bac462c20a9aae230/pkgs/applications/office/libreoffice/default.nix
- Nixpkgs Hunspell dictionary definitions (locked revision): https://github.com/NixOS/nixpkgs/blob/0239e8531fa85b5e6c75eb4bac462c20a9aae230/pkgs/by-name/hu/hunspell/dictionaries.nix
- Home Manager LibreOffice module (locked revision): https://github.com/nix-community/home-manager/blob/b477e688fdb29844e805cc87dd2417875fbdb853/modules/programs/libreoffice.nix

Upstream application documentation to re-check at implementation time:

- Zotero LibreOffice manual installation: https://www.zotero.org/support/word_processor_plugin_manual_installation
- Zotero word processor plugin troubleshooting: https://www.zotero.org/support/kb/word_processor_plugin_installation_error
- WritingTool: https://writingtool.org/
- WritingTool source and releases: https://github.com/writingtool-org/writingtool
- LanguageTool supported languages: https://help.languagetool.org/hc/en-us/articles/39254526141463-What-languages-does-LanguageTool-support
- NixGL: https://github.com/nix-community/nixGL
- Catppuccin LibreOffice assets (pinned commit): https://github.com/catppuccin/libreoffice/tree/ffcbb74525eb2837b214cd5a3f2570eb7b1f3dc0

Upstream version, compatibility and artifact-hash details can change. Re-check the WritingTool release and its compatibility with the locked LibreOffice and Java packages before choosing a final version or hash.

## 8. Implementation status

Implementation authorised and partially completed on this feature branch.
The shared LibreOffice Qt application module, German/`en_GB-ize`
Hunspell dictionaries, hash-pinned WritingTool 26.10 extension staging,
and upstream Catppuccin LibreOffice theme assets/helper are configured and
included in static regression checks. WritingTool is
staged for one-time user installation through Extension Manager; it is not
auto-registered. Offline grammar behaviour and locale coverage still require
real-host testing. Documentation records Zotero's one-time Writer integration. No NixGL wrapper,
host-specific graphics change, live profile mutation or deployment has been
performed. Nix evaluation/build and all real-host GUI tests remain outstanding.
