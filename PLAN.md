# PLAN.md — Yogurt meeting transcription application

## Status and scope

- Base branch: `kubuntu`
- Base commit: `29b6adf9736203056c319f933f9cf514d242fba3`
- Feature branch: `feat/yogurt-meeting-transcription`
- Owner approved creation of this feature branch and this implementation plan.
- Implementation, pull-request creation, merge and live deployment are not authorized by this plan.
- This file replaces the inherited root `PLAN.md` on this feature branch only. The existing `kubuntu` branch and its existing plan remain untouched.
- The implementation is for the three Kubuntu desktop hosts only. `bmrc-hpc` is explicitly excluded.

## Approved requirements

1. Add FrigadeHQ Yogurt, the local AI meeting recording, transcription and notes application, to the Kubuntu desktop configuration.
2. Use a Nix-managed, immutable, version-pinned package based on Yogurt's upstream Linux x86_64 AppImage, preferably by extracting the AppImage into a Nix derivation rather than installing a mutable AppImage file.
3. Nix/Home Manager is the sole authority for application version changes and updates. Yogurt must not attempt to overwrite or self-update the immutable Nix-managed application.
4. Install on `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1`, through the shared desktop application composition. Do not install on `bmrc-hpc`; do not add Yogurt, its models, graphical dependencies or services to the HPC composition.
5. Account explicitly for first-run model downloads, background notes-model downloads, disk capacity and model persistence. The models must remain outside the Nix store and survive application upgrades and rollback.
6. Leave transcription/LLM model choice, model downloads, verification, removal and model lifecycle under Yogurt's own Settings and application logic.
7. Prefer a declarative Home Manager option for the writable model directory, using Yogurt's supported `YOGURT_MODELS_DIR` environment variable. A reasonable default is `${XDG_DATA_HOME:-~/.local/share}/Yogurt/models`. Verify how the desktop launcher receives the environment; use an application-local wrapper if that is more reliable than session-wide variables.
8. Investigate whether the existing application-local nixGL Mesa wrapper is required. Do not wrap speculatively and do not introduce graphics paths into the Kubuntu Plasma session.
9. Preserve Kubuntu ownership of Plasma, KWin, Qt, KF6, portals, PipeWire and system services. No Nix-built KDE runtime, native Plasma plugin, system service, privileged installer, or duplicate APT application installation.
10. Preserve Yogurt's writable profile, meeting database, recordings, settings, logs, native helper binaries and desktop integration.
11. Provide an optional, user-scoped PipeWire null sink for hybrid meetings. When explicitly selected, conference output is routed to a silent virtual sink whose monitor Yogurt captures as the `them` track; default microphone input can be set to that silent monitor so it does not capture the room. Do not change the normal audio defaults or install the sink on BMRC.

## Repository findings

- `AGENTS.md` makes Kubuntu the owner of the OS and desktop runtime. Nix/Home Manager owns independent user applications, user-space configuration and declarative application services. Application modules belong under `home/applications/`; explicit imports are preferred.
- `home/common.nix` imports `home/applications` for the three workstation compositions. The `bmrc-hpc` composition is separate and must not import the desktop or application bundle.
- `home/applications/default.nix` explicitly imports `firefox`, `web-apps.nix`, `productivity.nix`, `libreoffice.nix` and `spotify.nix`. A focused `yogurt.nix` module can be registered here for all desktop hosts.
- `home/applications/firefox/default.nix` provides a precedent for Home Manager-owned application versions and the use of `config.lib.nixGL.wrap`.
- `home/applications/productivity.nix` uses `home.packages` for independent applications.
- `home/desktop/default.nix` imports the desktop modules for the Kubuntu hosts; no Yogurt-specific Plasma module should be necessary unless desktop-launcher integration requires one.
- `docs/application-modules.md` documents application conventions and the evidence-based graphics-wrapper policy.
- The repository uses flakes and a committed `flake.lock`. Ordinary configuration changes must not refresh unrelated dependencies or change `home.stateVersion`.
- Static validation is run through `scripts/check` / `scripts/check-static` and `nix flake check`; on-host deployment checks use the repository's documented apply/check workflow.
- The existing `PLAN.md` on `kubuntu` describes the prior Klipper/Emojier/Vicinae feature. It is preserved on the base branch; replacing it here is feature-branch-only.

## Upstream Yogurt findings

Project: https://github.com/FrigadeHQ/yogurt

- License: MIT.
- Linux target: x86_64 AppImage; upstream documentation supports Ubuntu 22.04 or newer compatible systems with PulseAudio or PipeWire.
- Published minimum memory: 8 GB.
- The latest release observed during investigation is `v0.3.127`, published 2026-12-28. Its Linux x86_64 AppImage asset is approximately 575.6 MB. Re-check the latest release and exact asset at implementation time; do not silently follow a mutable latest URL.
- The release contains `Yogurt-linux-x86_64.AppImage` and `Yogurt-linux-x86_64-setup.AppImage`. Select the normal AppImage unless investigation demonstrates a reason to use the setup-named asset.
- The upstream package is Electron-based and bundles application resources and native helper executables. Its Linux build uses a launcher that selects XWayland when running in a Wayland session with both `WAYLAND_DISPLAY` and `DISPLAY` present. Preserve this upstream behaviour.
- The application contains Rust helpers for Linux recording/system integration and transcription helper binaries. Native build instructions mention Rust, CMake, `libpulse-dev` and `pkg-config`; this is a reason to inspect the shipped AppImage/runtime closure rather than assuming every dependency is provided by the archive.
- Yogurt documents PulseAudio or PipeWire support. The target Kubuntu desktop owns and supplies PipeWire and its PulseAudio-compatible interface.
- The upstream app uses the AppImage update feed for Linux self-updates only when `APPIMAGE` is present. Its updater logic must be confirmed at the pinned source version; extracting and launching outside the AppImage mount should normally leave that update path inactive. Verify rather than relying solely on this inference.
- Yogurt's normal Linux application profile is `~/.config/Yogurt`, or `$XDG_CONFIG_HOME/Yogurt`. It contains application settings, meetings, recordings and logs.
- Yogurt's model directory is independent of its profile. By default it is `<profile>/models`; an absolute `YOGURT_MODELS_DIR` overrides it. Upstream `app/src/main/paths.ts` documents model files currently in the approximate 5–12 GB range. The actual set varies with the hardware-selected models, language support and optional capabilities.
- First run checks hardware and transcription speed, downloads a speech model, and can make recording/transcription available while the notes model continues downloading in the background. Further models can be downloaded later. Yogurt owns this lifecycle and provides model inventory/removal controls in Settings.
- Upstream `app/src/main/setup.ts` includes a disk-space headroom check (currently a 10 GB headroom constant); test the exact behaviour and user-facing errors at the selected release.
- The upstream help documentation says offline notes and questions are available after the notes model is installed. Model downloads require network access; meetings and local inference are processed on the computer.
- The optional local MCP integration is opt-in. Keep it disabled unless the user explicitly enables it inside Yogurt.
- The AppImage itself is not the model store. Do not put downloaded models, profile data or recordings in the Nix store or in a Nix derivation.

Useful pinned-at-implementation source files (use the exact selected release/tag, not moving main):
- `app/electron-builder.yml`: Linux AppImage format, executable name, application ID/desktop name, resource packaging, helper executables and app icon.
- `app/build/linux-launcher.sh`: Wayland/XWayland launch behaviour.
- `app/src/main/updates.ts`: updater enablement and Linux AppImage condition.
- `app/src/main/paths.ts`: profile and model directory selection.
- `app/src/main/setup.ts`: first-run setup, disk-space handling, model download flow and background notes model.
- `app/src/main/models.ts`: model inventory, downloaded-file verification and removal.
- `docs/README.md`: Linux installation, requirements, data locations, privacy and model behaviour.
- `docs/building.md`: native helper build requirements; use only if source-building becomes a justified alternative.

## Proposed architecture

### 1. Focused Home Manager application module

- Add `home/applications/yogurt.nix` and import it from `home/applications/default.nix`.
- Prefer a focused Home Manager option namespace, for example `programs.yogurt.enable` and a configurable `programs.yogurt.modelsDirectory`, if the repository's module conventions and option availability permit it. Otherwise implement equivalent local module options without shadowing an existing upstream Home Manager module.
- The module should declare the immutable application package, desktop entry, launcher wrapper and model directory environment override.
- Make the module's scope explicit: it is imported only by the shared Kubuntu application composition. Do not add it to `home/profiles/hpc.nix`, `home/hpc` or any HPC composition.
- Retain an independently writable user profile at Yogurt's normal XDG config path. Do not relocate the whole profile merely to relocate the model files.

### 2. Pin and extract the upstream AppImage

- Pin an exact Yogurt release/tag (initial investigation observed `v0.3.127`) and the exact Linux x86_64 AppImage asset URL.
- Retrieve and verify a cryptographic digest for the exact release asset. Prefer a SHA-256/SRI hash recorded by the repository; if upstream release metadata only provides SHA-512, verify it and record the strongest usable integrity hash with provenance. Never use a mutable latest-download URL as the Nix source.
- Check GitHub release asset metadata and upstream release notes for architecture, asset identity, file size and digest. Confirm that the release tag resolves to an immutable source revision if source files are inspected.
- Investigate the pinned Nixpkgs `appimageTools` helpers. Prefer the supported extraction helper (such as `appimageTools.extract`) if it can unpack this AppImage reproducibly at build time. Otherwise use the minimal pinned extraction tooling needed for AppImage/SquashFS unpacking.
- Extraction is a build-time operation. It must not require FUSE, sudo, network access at launch or mutable state. Establish whether the AppImage runtime's `--appimage-extract` works in the Nix sandbox; record the required unpack flags/toolchain and output layout.
- Preserve the extracted app's executable, its upstream Linux launcher (including XWayland selection), Electron resources, `resources/bin` native helpers, icons, desktop file metadata and other required resources.
- Ensure executable bits and relative paths remain correct. Do not copy the AppImage to a writable user directory and do not execute the AppImage in place at every launch.
- Inspect dynamic dependencies of the shipped ELF binaries and helper programs. Resolve only missing runtime libraries through the package's own closure or appropriate launch wrapper; do not export Nix Qt/KDE paths into Plasma. Preserve distro-provided PipeWire/PulseAudio service ownership.
- Confirm that the application starts from the extracted output without requiring FUSE 2 on the end-user host. If extraction removes that runtime dependency, document this explicitly; do not add `libfuse2t64` through Ansible without evidence that it is still required.
- Include the upstream MIT licence and release/source provenance in the package output or documentation.

### 3. Immutable updates and writable state

- Nix controls the Yogurt release version and package hash. Updating Yogurt is an explicit package-version/hash change, independent of model downloads.
- Ensure upstream self-updating is inactive for the extracted launch path. At the pinned source version, inspect `updatesOn`, the presence of `APPIMAGE`, packaged metadata and the updater feed configuration. If a setting or patch is needed to suppress the updater, keep it narrow and fail-closed; do not patch unrelated updater behaviour.
- The installed launcher must execute the Nix-store package and may not mutate it. Do not enable a mutable AppImage auto-update mechanism.
- Keep settings, meetings, recordings, logs and downloaded models in writable user-owned directories. Never include user data or model files in package outputs, flake evaluation, build derivations or activation closures.
- A Home Manager rollback must restore only the previous application package/configuration; it must not roll back, delete, migrate or rewrite Yogurt's profile or models.

### 4. Declarative model directory while leaving model lifecycle to Yogurt

- Use the upstream-supported absolute `YOGURT_MODELS_DIR` override.
- Proposed default: `${config.xdg.dataHome}/Yogurt/models` (normally `~/.local/share/Yogurt/models`). Keep Yogurt's normal profile under `~/.config/Yogurt` so meeting data, recordings, settings and logs remain distinct from large model files.
- Expose the path as a Home Manager module option so the owner can change it declaratively for a different disk or mount. Avoid hardcoding a machine-specific external volume path in the common module.
- Guarantee the model directory exists and is writable before launch, but do not seed it with models, create fake inventory markers, change ownership recursively, or overwrite existing data.
- Set the environment for both desktop-entry launches and explicit command-line launches. Compare `home.sessionVariables`, `environment.d` and an application-local wrapper in the target Plasma/D-Bus environment. Prefer a small wrapper that sets only `YOGURT_MODELS_DIR` and then execs the pinned upstream launcher if session propagation is not reliable. Do not add Yogurt-specific variables to Plasma's global QML/Qt environment.
- Do not declare Yogurt's individual model choices, model IDs, model download state or versioned model files in Home Manager. Yogurt remains the authority for selecting, downloading, verifying, upgrading and removing its models.
- On first launch, inform the user through documentation that model downloads are separate from the application package and occur at runtime. The initial model footprint is currently documented as approximately 5–12 GB, with further or upgraded models possible.
- Include disk planning guidance: allow at least the actual Yogurt-reported requirement plus its application headroom; do not codify a fixed disk-capacity promise based solely on the approximate range. Verify upstream's free-space check, partial-download cleanup/resume behaviour and errors on nearly full disks.
- Test a slow/interrupted download, restart/resume, background notes-model download, model replacement, model removal and application upgrade. Verify application updates do not redownload all models and model directory changes do not silently move or delete existing files.
- Preserve user control over storage location and model selection inside Yogurt where upstream exposes it. Home Manager owns only the environment override/path default; it must not fight the application's own model preferences.

### 5. NixGL graphics wrapper investigation

The repository's graphics policy is evidence-based. Existing precedents:
- Firefox and FirefoxPWA use application-local nixGL.
- Zotero required nixGL after an unwrapped runtime showed no GL maps/render FD and failed EGL initialisation; the wrapped build loaded Mesa/GLVND and used `renderD128`.
- Obsidian, VS Code and Fiji/QuPath also have documented, application-specific graphics evidence and different dispositions.
- Spotify and Bitwarden remain unwrapped where upstream disables acceleration or wrapping has no benefit.

For Yogurt:
- Do not assume an Electron application needs nixGL merely because it is Electron.
- First build and run the extracted package unwrapped on the target Kubuntu Plasma Wayland host.
- Inspect Electron GPU-process logs and `chrome://gpu` or equivalent supported diagnostics. Record active backend/renderer, EGL/GL errors, software fallback, DRI/render-node FDs and representative GPU activity.
- Exercise the main window, live recording widget, meeting list, transcript rendering, scrolling and window transitions. Separate UI rendering from AI model execution: Yogurt may use CPU/GPU independently for speech and LLM inference.
- Repeat with `config.lib.nixGL.wrap` (the repository's existing pinned Mesa wrapper) while preserving the same executable, resources, profile, model directory and workload.
- Compare renderer correctness, GPU-process stability, visible responsiveness, device selection and resource activity. Do not infer GPU acceleration solely from an open render node or library mapping.
- Adopt nixGL only if the unwrapped package demonstrably fails or materially falls back and the wrapped package restores correct, useful rendering on the actual hardware. Record per-host limitations where the three machines differ.
- If the application works acceptably unwrapped, keep it unwrapped. If wrapping is required, wrap only Yogurt's application package/launcher; do not modify global `targets.genericLinux.nixGL`, plasma environment scripts, session variables or Kubuntu graphics packages.
- Vulkan, VA-API, CUDA and GPU inference are separate capabilities; do not enable them through nixGL without an independently demonstrated need and explicit scope.

### 6. Desktop, audio and Wayland compatibility

- Retain upstream Electron/Wayland behaviour. Verify whether the shipped Linux launcher forces XWayland when `WAYLAND_DISPLAY` and `DISPLAY` are both set, and preserve that branch unchanged unless live evidence demonstrates a necessary, narrowly scoped adjustment.
- Check Electron sandbox execution under Kubuntu 26.04 and the target kernel's unprivileged user namespace policy. Do not solve sandbox failures by running the app as root, using a privileged setuid helper without owner approval, or weakening system-wide security.
- Verify the packaged Rust audio helper can load its required libraries and communicate with the desktop's PulseAudio-compatible PipeWire server.
- Test microphone enumeration, system/call audio capture, simultaneous recording sources, device changes and Bluetooth headset behaviour. Do not change PipeWire or WirePlumber global policy without a demonstrated issue and separate justification.
- Verify the app's tray icon, notifications, desktop entry, WM_CLASS/application ID, startup visibility and quit behaviour in Plasma. Confirm there is no unwanted auto-recording or MCP activation.
- Request any first-run microphone/audio access only through the application's supported runtime flow. Do not add broad permissions or system-level rules without evidence.
- Avoid installing a second Qt/KDE stack, Nix portal implementation or any Nix-built native Plasma component.

## Files expected to change during implementation

Expected minimum:
- `home/applications/yogurt.nix` — pinned package, extraction, launch wrapper, options and desktop integration.
- `home/applications/default.nix` — explicit module import.
- `flake.lock` — only if a new input is genuinely required; prefer a fixed-output source fetch if that keeps the dependency graph simpler.
- `scripts/test-yogurt.py` — static/regression tests for pinning, extraction, updater disablement, wrapper environment, host scope and writable-state boundaries.
- `docs/application-modules.md` — installation, host scope, model-storage location, first-run downloads, updates, privacy and recovery.

Potential additional files only if needed:
- `flake.nix` — minimal input change, only if the selected packaging design needs a pinned flake input.
- `home/applications/icons/yogurt.svg` or equivalent — only if upstream's extracted icon/desktop entry is missing or unsuitable.
- `scripts/check-static` — register the targeted Yogurt regression test.
- A dedicated model-storage runbook if the final option requires a documented external filesystem path.

Do not edit Ansible, system packages, Plasma plugins, HPC modules, HPC scripts or unrelated applications unless a verified runtime blocker is found and explicitly approved.


### Hybrid-meeting silent output mode

- Provide a Home Manager-managed user drop-in under `~/.config/pipewire/pipewire-pulse.conf.d/` that loads PipeWire's built-in `module-null-sink` as `yogurt_hybrid_silent`. It creates the monitor source `yogurt_hybrid_silent.monitor`.
- Keep this as an optional route, not the normal default. The user selects it for a hybrid meeting using `pactl set-default-sink yogurt_hybrid_silent`; route any already-running conference playback stream to that sink as needed.
- For a meeting in which another laptop provides the room microphone/speaker, set the default source to `yogurt_hybrid_silent.monitor` or explicitly choose that silent source in the conferencing application, and mute Yogurt's own microphone control. Apps explicitly pinned to a hardware microphone can bypass the default source and must be muted in their own controls.
- Yogurt's Linux recorder captures the default sink monitor as the `them` track. Its upstream smoke test confirms that a monitor used as the default source is not mis-recorded as the `me` track. Confirm this against the exact pinned Yogurt release at implementation time.
- Document how to save and restore the exact pre-meeting default sink/source and how to move existing sink-input streams. Switching the default sink does not necessarily move already-connected streams.
- This is a user-level PipeWire Pulse config drop-in only. Kubuntu continues to own PipeWire binaries, system services, hardware devices and session manager. Do not modify system PipeWire/WirePlumber policy or permanently change ordinary audio defaults.
- Verify that the virtual sink has no physical output connection, appears in `pactl list short sinks`, exposes the monitor source, and that Yogurt records its monitor while the laptop's hardware speakers remain silent.

## Implementation phases

### Phase 1 — Verify upstream release and packaging primitives
1. Re-check the current Yogurt release, tag, Linux x86_64 AppImage asset, size and cryptographic digest.
2. Inspect pinned Nixpkgs AppImage extraction helpers, required sandbox facilities and packaging patterns.
3. Extract a local copy for inspection and inventory the main executable, launcher, icons, desktop file, helper binaries, libraries and dynamic dependencies.
4. Confirm the upstream updater's exact behaviour when launched from the extracted package.
5. Record the package closure and expected Nix store size separately from model storage.

### Phase 2 — Implement the immutable Nix package
1. Add a focused Nix package definition within the Home Manager module or a dedicated package expression following repository conventions.
2. Fetch the exact pinned AppImage by immutable URL and verified hash.
3. Extract reproducibly at build time and preserve required upstream layout and executable bits.
4. Add only the missing runtime dependencies and application-local launch environment.
5. Preserve upstream desktop identity, icon, XWayland launcher behaviour and licence.
6. Make self-updating inactive for the extracted package; prove this with a regression test or a source-level check tied to the pin.

### Phase 3 — Home Manager integration and model storage
1. Add the focused `home/applications/yogurt.nix` module and explicitly import it.
2. Expose the model directory as a declarative Home Manager option with an XDG data-directory default.
3. Ensure the launcher receives the configured absolute `YOGURT_MODELS_DIR` consistently from Plasma menu, desktop file and terminal.
4. Keep the normal Yogurt profile path writable and separate.
5. Register Yogurt only through the shared desktop application bundle, excluding `bmrc-hpc`.
6. Add documentation about model capacity, first-run downloads, background downloading, offline behaviour, storage override and backup/rollback boundaries.

### Phase 4 — NixGL A/B verification
1. Test the unwrapped package first.
2. Record Electron GPU diagnostics and a representative UI workload.
3. Repeat with the existing application-local nixGL wrapper.
4. Select the simplest acceptable configuration based on measured evidence.
5. Record results and untested host/hardware combinations honestly.

### Phase 5 — Automated validation and runtime acceptance
1. Add regression tests for exact source pin/hash, extraction, launcher paths, updater inactivity, model-directory option/environment, writable-state separation and HPC exclusion.
2. Run formatter and `scripts/check-static`.
3. Run `nix flake check` and build all selected Home Manager host configurations.
4. Verify `flake.lock` did not receive unrelated updates.
5. Deploy/check only with the repository's explicit workflow after implementation is separately authorized.
6. Perform live acceptance on each physical Kubuntu host, including microphone, system audio, model download, transcript, tray, Wayland/XWayland, graphics and persistence tests.

## Acceptance criteria

- Yogurt appears as an application in Plasma on all three Kubuntu desktop hosts and does not appear in the BMRC HPC environment.
- The Nix package is reproducible, immutable, tied to a specific upstream release and protected by a verified content hash.
- Build-time extraction does not require FUSE or privileged operations; the installed app launches without an AppImage mount.
- The application retains its native helper binaries, desktop identity, icons, audio integration and upstream Wayland launcher logic.
- The Nix-managed installation cannot self-update or modify its store path.
- Application upgrades and Home Manager rollback do not delete or replace user profile data, recordings or models.
- The first launch downloads models into the writable configured directory; the app can finish setup, resume interrupted downloads and complete background notes-model download.
- The model directory is configurable through Home Manager, separate from `~/.config/Yogurt`, and outside `/nix/store`.
- Model selection and lifecycle remain under Yogurt's own Settings; Home Manager does not pin model choices or manage mutable model contents.
- The first-run storage requirement and ongoing model growth are documented and tested against upstream's space checks.
- NixGL is included only if the comparative live test demonstrates a genuine need. No system-wide graphics/desktop runtime boundary is crossed.
- All three desktop host configurations evaluate/build, static regression checks pass, and the flake lock remains controlled.
- No claim of live runtime success is made until the physical-host tests have actually been run.

## Risks and decision gates

- **AppImage extraction:** upstream may rely on runtime paths or loader behaviour that are not preserved by generic extraction. If a correct extraction cannot be packaged without a large or fragile FHS workaround, stop and report the specific dependency/loader failure before changing to a source build or mutable AppImage design.
- **Native libraries:** bundled helpers may depend on host PulseAudio/PipeWire compatibility libraries or other system libraries. Inspect each required ELF dependency and avoid installing duplicate desktop components.
- **Electron sandbox:** the target OS may impose namespace restrictions. Do not weaken security or introduce privileged setup without explicit approval.
- **GPU rendering:** NixGL may be required on one machine and unnecessary on another. Follow measured results and keep any wrapper local to the app.
- **Disk capacity:** the app package is roughly 576 MB at the observed release, while initial models are documented around 5–12 GB and further models may increase that total. Model downloads must not happen during build or activation. Yogurt's own disk-space/headroom check and actual model sizes are authoritative at runtime.
- **Model location changes:** changing `YOGURT_MODELS_DIR` does not imply Yogurt migrates old model files. Do not move or delete old directories automatically; document a safe, user-directed migration if needed.
- **Update cadence:** keep application release updates separate from model downloads and from the root flake's unrelated dependency updates.
- **Upstream drift:** inspect the exact pinned release before implementation; do not assume the current `main` branch still matches `v0.3.127`.

If any feasibility gate fails, stop at the smallest blocker, document exact evidence and alternatives, and seek approval before broadening scope.

## Explicitly out of scope

- Installing Yogurt on BMRC HPC or any headless/CLI-only composition.
- Installing Yogurt through APT or managing it as a mutable user-downloaded AppImage.
- Building or maintaining a fork of Yogurt unless upstream packaging is unusable and a separate decision authorizes the work.
- Nix-managed selection or downloading of individual AI models.
- Moving, deleting, backing up or migrating existing meeting data/models automatically.
- Enabling MCP, external AI providers, calendar integrations or AI-app access by default.
- Changing PipeWire/WirePlumber policy, global graphics settings, Plasma/KWin/Qt runtime, portal implementations or security policy without a separately evidenced and approved requirement.
- Creating a pull request, merging, deploying or changing physical hosts as part of plan creation.
