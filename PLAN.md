# PLAN.md — Hardware acceleration for Nix graphical applications

## 1. Scope and execution gate

Approved planning branch: `feat/firefox-nixgl-acceleration`, based on `kubuntu` at `dff39965298017f6abff363e1f81754307974568` (10 December 2026).

This commit is planning only. Implementation, deployment and opening or merging a PR require separate authorization. Replace the previous root PLAN.md on this branch only.

- Enable GPU-backed rendering (WebRender/WebGL) and hardware video decoding (VA-API where supported) for regular Firefox and all six FirefoxPWA sites.
- Investigate Zotero, Fiji, QuPath, VS Code, Obsidian, Bitwarden Desktop and Spotify; wrap each where necessary and technically compatible, otherwise document evidence for retaining it unwrapped or a blocker.
- Document the selection procedure for future Nix graphical applications.
- Intel/Mesa is the authoritative display backend on all three hosts. NVIDIA RTX 5060 Ti on workstation-orcrb remains compute-only.
- Preserve Kubuntu ownership of kernel, firmware, drivers, Plasma, KWin, Qt/KF6, portals and system services. No global graphics environment injection, system driver replacement, NVIDIA offloading, profile migration or security sandbox relaxation.

## 2. Repository findings

- `flake.nix` imports pinned nixpkgs, Home Manager, plasma-manager and Spicetify-Nix; homeFor builds three x86_64-linux configurations. No nixGL input exists. Current nixpkgs revision: 0239e8531fa85b5e6c75eb4bac462c20a9aae230; Home Manager: b477e688fdb29844e805cc87dd2417875fbdb853.
- `home/common.nix` enables targets.genericLinux; `home/desktop/default.nix` explicitly disables targets.genericLinux.gpu.enable. Keep both decisions.
- `home/applications/firefox/default.nix` enables Firefox, preserves .mozilla/firefox, enterprise policies, pinned Zotero Connector and MIME defaults. addons.nix and customization.nix manage extensions, native messaging and non-destructive CSS linking.
- `home/applications/web-apps.nix` overrides firefoxpwa-unwrapped, merges runtime policies, patches toolbar code and uses pkgs.wrapFirefox. Its embedded Firefox is independent of regular Firefox. Six stable site IDs, URLs and icons cover Teams, Oxford Outlook, ACMT SharePoint, ChatGPT, Oxford OneDrive and BioRender.
- `home/applications/productivity.nix` installs Bitwarden Desktop, GIMP, Inkscape, pdfpc, yEd and enables Obsidian. Zotero is installed in the Firefox module; Spotify is managed by `home/applications/spotify.nix` through Spicetify.
- Research profile on workstation-orcrb and laptop-xps imports development.nix (VS Code) and imaging.nix (Fiji and QuPath). QuPath is an upstream pinned binary inside buildFHSEnv with libGL. laptop-xps-2in1 does not import these modules.
- Alacritty and KDE-integrated apps are Kubuntu packages, not wrapper targets. Wofi, yEd, pdfpc, GIMP and Inkscape have no established need for initial wrapping. GIMP OpenCL and scientific compute acceleration are separate concerns. Panel Colorizer's sanctioned native plugin exception is unchanged.
- AGENTS.md prohibits global runtime contamination and requires pinned-source verification and live hardware acceptance. scripts/check-runtime-ownership and scripts/check-static enforce existing boundaries.

## 3. Baseline and technical selection

Before changes, on each authorized target record session type, display GPU, kernel driver, render-node access, host GL/EGL and VA-API capability, Firefox about:support graphics/media fields and WebGL renderer. Use host tools such as lspci -k, glxinfo -B, eglinfo, vainfo and intel_gpu_top where available; record missing tools rather than inventing results. Avoid collecting profile contents or credentials. Distinguish codec support from browser policy and software fallback. Compare identical workloads before and after wrapping, fully closing existing browser processes between launches.

Preferred solution: pinned nix-community/nixGL with its nixpkgs input following the repository's nixpkgs. Use Home Manager's per-application nixGL integration if supported by the pinned revision. Verify exact option names, package-set shape, wrapper API, package override behavior, desktop entry rewriting and VA-API driver exposure from pinned upstream sources before coding. Candidate API: targets.genericLinux.nixGL.packages, defaultWrapper = "mesa", config.lib.nixGL.wrap. These are proposals, not verified against the exact pin. The pinned upstream file retrieval during planning failed; resolve before implementation.

Keep evaluation pure and buildable on generic CI, without host GPU detection, impure NVIDIA version discovery or unrelated lock updates. Pin only the required new dependency and document the lock change. Prefer Mesa wrapper for all hosts. If native integration cannot preserve package semantics or runtime isolation, use a narrow package-specific wrapper around the final executable/runtime with matching pinned graphics libraries, or evaluate a supported alternative. Do not silently switch Firefox to apt or Flatpak. Report blockers and seek approval for any ownership change.

References to verify:
- https://github.com/nix-community/nixGL
- https://github.com/nix-community/home-manager/tree/b477e688fdb29844e805cc87dd2417875fbdb853
- https://github.com/NixOS/nixpkgs/tree/0239e8531fa85b5e6c75eb4bac462c20a9aae230
- https://github.com/filips123/PWAsForFirefox
- https://support.mozilla.org/en-US/kb/upgrade-graphics-drivers-use-hardware-acceleration

## 4. Firefox and FirefoxPWA implementation

1. Add the pinned dependency in flake.nix/flake.lock and pass its package set through homeFor; configure shared per-app integration in the existing common/desktop composition. Keep genericLinux.gpu.enable false. Do not modify plasma-workspace/env scripts or session-wide LD_LIBRARY_PATH, LIBGL_DRIVERS_PATH, LIBVA_DRIVERS_PATH, EGL/Vulkan/Qt variables.
2. Inspect pinned Home Manager Firefox module and nixpkgs wrapFirefox implementation. Ensure policies, native messaging and package overrides are applied before the final graphics wrapper, or use the native wrapper mechanism if it preserves override semantics. Avoid blindly assigning a wrapped derivation to programs.firefox.package if the module subsequently overrides it.
3. Preserve configPath, writable profiles, profiles.ini, existing preferences, extensions, Firefox Color, Cascade CSS, Tridactyl, Zotero Connector, KDE portal file picker, MIME defaults and app update policy. Preserve executable names, desktop IDs, icons, arguments, URL forwarding and window matching. Do not introduce a duplicate Firefox installation.
4. Inspect FirefoxPWA's pinned package and Home Manager module to trace the actual embedded runtime execution path. Wrap the real browser process, not merely the management CLI or native messenger if that fails to reach it. Preserve existing policy merge, toolbar patch, site IDs, icons, profiles and writable state. Verify all six launchers and actual GPU use; do not assume regular Firefox changes propagate.
5. Diagnose VA-API separately from GL. Verify matching libva and Intel media driver support for each GPU generation, codec and render node. Prefer supported defaults; add narrowly scoped driver paths or changeable Firefox preferences only when baseline evidence and pinned upstream behavior justify them. Do not force unsupported codecs, disable RDD sandbox, bypass blocklists indiscriminately or change global permissions. If a host lacks a codec or supported hardware path, record that limitation and distinguish it from a wrapper defect.
6. Check child-process environment inheritance: distro Okular, Dolphin, KDE portal and other external handlers must not receive incompatible Nix libraries. Test actual external launches; if necessary use a narrow, verified environment boundary for host application execution, preserving portal integration. Do not sanitize the browser's own GPU subprocess environment indiscriminately.

## 5. Additional application audit and conditional wrapping

For every application below, record package/version, host scope, actual launch path, baseline rendering backend, representative workload, wrapper trial if warranted, regression results and final decision: wrap / retain unwrapped / blocked. Missing live evidence is pending, not proof of success. Do not wrap solely because an application has a GUI.

| Application | Scope / source | Investigation and acceptance |
| --- | --- | --- |
| Zotero | All; firefox/default.nix | Inspect bundled Gecko runtime and renderer; test PDF viewing, connector, external links, sync and writable database. Preserve exact existing insecure ESR exception; do not broaden it. |
| Fiji | Research; imaging.nix | Test ordinary image viewing and representative OpenGL/3D Viewer workload; inspect Java/JOGL native libraries. Preserve updater policy and plugins. |
| QuPath | Research; imaging.nix | Inspect FHS namespace and JavaFX Prism renderer; test image navigation and overlays. Determine whether wrapper environment and driver paths survive FHS boundary; if necessary integrate inside FHS rather than wrapping only outer launcher. Preserve pinned binary and desktop entry. |
| VS Code | Research; development.nix | Inspect Electron GPU status/logs, rendering and terminal; test Settings Sync, writable extensions/settings and external tools. Preserve code CLI and desktop entry. |
| Obsidian | All; productivity.nix | Inspect Electron renderer; test vault editing, canvas and external links. Preserve writable vaults and settings. |
| Bitwarden Desktop | All; productivity.nix | Inspect Electron renderer; test normal launch, unlock and browser integration without exposing secrets. Preserve security and sandbox behavior. |
| Spotify | All; spotify.nix | Inspect pinned Spicetify module and final themed client; test rendering, playback, theme and launchers. Wrap final themed package only if supported; do not replace it with vanilla Spotify. |

For Electron apps, use supported GPU diagnostics and logs where available; avoid forcing flags that disable sandbox or override driver blocklists. Test only relevant features and use disposable or owner-approved data. Preserve host selection and native Home Manager modules. No speculative wrapper framework: reuse the native helper or a small shared helper only if multiple applications actually need it.

## 6. Future application policy

Update docs/application-modules.md and, if appropriate, docs/architecture.md with a short decision guide:
- Prefer distro packages for desktop-integrated KDE apps; never wrap Plasma or KWin.
- For independent Nix apps using OpenGL/EGL, Vulkan, WebGL, Electron, JavaFX/JOGL or 3D visualization, first measure real GPU use and failures. Use the shared Mesa wrapper when justified.
- Select Vulkan support only for apps that need it; test actual Vulkan device selection. VA-API is a separate video path; OpenCL/CUDA and compute/container GPU support are not solved by nixGL.
- Examples of future candidates (not installation requests): Blender, Krita, CAD/3D viewers, Chromium browsers, GPU terminals if Nix-owned, and Vulkan applications.
- Preserve final package customization, desktop launchers and runtime boundaries; document host-specific exceptions and rollback. Recheck after nixpkgs/nixGL updates.

## 7. Automated verification

- Run nix fmt -- --ci and ./scripts/check (existing static checks, all-host builds and nix flake check). Use the repository's pinned dev shell/workflow; inspect scripts/check and CI before invoking.
- Extend existing tests or add focused checks integrated into scripts/check-static/flake checks for all three hosts: expected package/launcher paths, no duplicate unwrapped launchers, final policy and native-messaging preservation, PWA runtime/launcher routing, research-only application scope and Mesa selection.
- Extend runtime ownership regression coverage to reject global graphics-library environment exports and unintended desktop runtime changes. Keep existing Panel Colorizer exception exactly as documented.
- Verify existing browser theming and profile tests still pass; test argument forwarding and external handler environment isolation where feasible without GPU hardware.
- Inspect flake.lock diff for unrelated updates; confirm no changes to Vault, host driver provisioning or Plasma startup. Preserve CI caching and pure evaluation. Generic CI cannot certify hardware acceleration.

## 8. Live acceptance matrix

On each authorized Kubuntu host (workstation-orcrb, laptop-xps, laptop-xps-2in1), use the normal repository deployment procedure after prerequisites are provisioned. If no system changes are needed, use ./scripts/apply HOST --home-only; full apply only if separately justified and authorized. Run ./scripts/check-kubuntu afterward.

- Firefox: launch from CLI, KDE menu, shortcut and HTTP/HTTPS MIME handler; confirm actual Intel GPU renderer, hardware WebRender and WebGL, not llvmpipe or software WebRender. Check about:support and real WebGL workload.
- VA-API: verify host and application capability, play known supported codec samples, inspect Firefox media diagnostics and actual Intel video-engine activity. Record codec, resolution, driver and observed decoding; do not equate availability or low CPU usage with proof. Verify Teams conferencing where authorized and supported, without requiring hardware encoding as a success criterion.
- PWA: independently verify embedded runtime GPU rendering and supported video decoding, then launch all six sites and test representative UI, login/redirect, icons, taskbar matching and policies. Use authorized sessions only; do not expose institutional credentials.
- Firefox regressions: profile, CSS, extension policies, Tridactyl native messaging, Zotero Connector, KDE file dialogs, downloaded PDF opened in distro viewer, external URLs and app handlers.
- Additional apps: perform the audit workloads on each applicable host; record before/after and any unsupported feature. Confirm NVIDIA remains compute-only and Kubuntu Plasma/portals remain healthy.
- Repeat Home Manager activation and restart applications to check idempotence. Record host-by-host results and unrun tests explicitly. Do not claim physical GPU verification from CI or a VM.


Definition of done: regular Firefox and all PWA launchers use the verified graphics solution; actual Intel hardware rendering and supported hardware video decoding are demonstrated on each available host, with unsupported codecs or unavailable hosts explicitly recorded; all seven additional apps have evidence-backed dispositions; future-app guidance is documented; no runtime ownership or profile regressions; repository checks pass or failures are reported and resolved before acceptance.

## 9. Rollback and delivery

Keep the previous Home Manager generation. Revert scoped wrappers and dependency changes (including lock entries if unused), rebuild and activate the previous configuration or use the documented Home Manager generation rollback. Close and restart affected apps. Restore only feature-specific preference changes if needed; do not delete browser profiles, PWA data, Zotero databases or other writable application state. Recheck launchers, MIME handlers and runtime ownership. No system GPU changes should require rollback.

Review final implementation diff against kubuntu, report actual checks and blockers, and keep changes on the feature branch. Do not merge, deploy or open a PR without separate authorization.

Planning verification: repository files and hardware declarations were inspected remotely. Exact pinned upstream wrapper implementation, Nix evaluation/build, and physical GPU tests have not been verified at this planning stage.
