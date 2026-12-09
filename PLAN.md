# PLAN.md — KRunner and workspace navigation

## 1. Scope and execution gate

Owner-approved planning specification, 9 December 2026. This commit is planning only. Do not implement, deploy, or open an implementation PR until separately instructed to execute this plan.

- Repository: https://github.com/jonasmac16/ubuntu-nix-environment
- Base: kubuntu, investigated at bf2af5efee08ef5567efeba9af5ed9bde75f8549
- Feature branch: feat/krunner-workspace-navigation
- Targets: workstation-orcrb, laptop-xps, laptop-xps-2in1; Kubuntu 26.04 LTS, Plasma 6 Wayland.
- Read AGENTS.md before implementation. Preserve distro ownership of Plasma, KWin, Qt, KF6, Baloo and KRunner; Home Manager owns user configuration. No additional native Nix KDE runtime, no unrelated dependency upgrades, no remote installation scripts.

## 2. Approved behaviour

| Shortcut | Required action |
| --- | --- |
| Meta+1–9, Meta+0 | Select numbered desktop; pressing its key again returns to last-used desktop |
| Meta+Z | Toggle between the last two active desktops, independently of numbered keys |
| Meta+Tab / Meta+Shift+Tab | Preserve next/previous positional desktop |
| Meta+. / Meta+, | Preserve next/previous positional desktop |
| Meta+Ctrl+number | Preserve move window without following |
| Meta+Shift+number | Preserve move window and follow, including existing keyboard-layout aliases |
| Meta+D | General KRunner |
| Alt+F2 | General KRunner |
| Meta+S | KRunner file-search runner only |

KRunner opens centrally. Enable filename and content indexing. Preserve Wofi completely as an installed, manually launchable application: its settings, Catppuccin styling, window rule and Krohnkite floating class remain. Remove only its Meta+D binding; do not assign a replacement shortcut.

## 3. Investigation and version-sensitive gates

Inspect the current branch and compare against the starting revision. Consult:
- [Repository instructions](AGENTS.md), [architecture](docs/architecture.md), [migration](docs/kubuntu-migration.md), [validation](docs/validation.md).
- [Upstream script](https://github.com/Sporif/desktop-auto-back-and-forth), including package/metadata.json, package/contents/code/main.js and license.
- [Pinned plasma-manager KRunner module](https://github.com/nix-community/plasma-manager/blob/a19a2a029fa180911bd89c554dca1616e10f4c1d/modules/krunner.nix), its shortcuts, hotkeys and KConfig writer modules.
- [KRunner developer documentation](https://develop.kde.org/docs/plasma/krunner/), [KDE KWin source](https://invent.kde.org/plasma/kwin), [Plasma Workspace](https://invent.kde.org/plasma/plasma-workspace), [KRunner framework](https://invent.kde.org/frameworks/krunner), [Baloo settings schema](https://github.com/KDE/baloo/blob/master/src/lib/baloosettings.kcfg).

Before editing, verify actual target Plasma/KWin/KF6 versions and distro runner metadata. Record exact upstream revisions and evidence for action names, plugin IDs, favourite ordering and single-runner invocation. Do not assume that current master matches installed Plasma 6.6. Where a live session is unavailable, mark runtime checks pending and use version-matched source; do not invent identifiers.

Important correction to initial investigation: upstream main.js registers ten actions named "Switch to Desktop N (AutoBackAndForth)" with default strings Meta+1 through Meta+10, not an explicit Meta+0 for desktop ten. Explicitly map ten to Meta+0. Upstream tracks the prior desktop via currentDesktopChanged and is data-only JavaScript; verify signal semantics and package loading on target KWin.

## 4. Implementation steps

### A. Integrate pinned KWin script

1. Select and verify an immutable upstream commit; record license (GPL-2.0-or-later in source), metadata and package layout. Add a non-flake input to flake.nix, pass it via extraSpecialArgs, and update only the new lock entry and root input mapping. Do not refresh unrelated inputs.
2. Add home/desktop/kwin/desktop-auto-back-and-forth.nix and import it from home/desktop/default.nix. Link the package directory to xdg.dataFile."kwin/scripts/desktop-auto-back-and-forth".source. Enable the exact metadata ID via programs.plasma.configFile."kwinrc".Plugins."desktop-auto-back-and-forthEnabled". No native library, new runtime path, or Ansible install unless a missing distro prerequisite is evidenced.
3. In home/desktop/kwin/keybindings.nix, explicitly clear native "Switch to Desktop N" bindings for all ten desktops and assign upstream action names to the existing number keys for active desktops only. Clear script actions above the configured count (overrideConfig=false preserves stale entries). Preserve window movement and all other shortcuts. Verify KGlobalAccel registration order and migration from existing profiles; ensure no duplicate bindings or stale default Meta+10.
4. For Meta+Z, prefer a verified native Plasma 6 last-used-desktop toggle action if available in the installed version. Do not confuse it with positional "Switch to Previous Desktop". If unavailable, implement the smallest data-only KWin script extension or reproducible patch to the pinned upstream script using its existing previous-desktop state; document the fallback and preserve upstream license. Register a distinct action, avoid duplicate registration, handle startup without history and removed desktops safely. Test that repeated Meta+Z alternates A/B and that switching via pager, numbered shortcuts or move-and-follow updates history correctly. No window movement on Meta+Z.

### B. KRunner shortcuts and position

1. Add a focused home/desktop/krunner.nix module and import it. Use programs.plasma.krunner.position = "center" (verified in pinned module).
2. Prefer native KRunner launch shortcut with both Meta+D and Alt+F2. Inspect pinned module's services/org.kde.krunner.desktop group versus existing org.kde.krunner.desktop group and verify actual KGlobalAccel serialization. Remove/clear obsolete Wofi command binding and any duplicate launch entries without resetting unrelated user shortcuts. Keep Wofi package, style and window rules unchanged.
3. Replace existing Meta+S general KRunner command with verified file-only single-runner action or distro KRunner invocation. Inspect installed runner metadata and KRunner CLI/DBus support (candidate baloosearch; verify before use). Prefer native runner-specific shortcut if supported; otherwise use a verified /usr/bin/krunner invocation or distro DBus interface via existing plasma-manager hotkeys mechanism. Do not emulate filtering with shell pipelines or globally disable other runners. Ensure normal KRunner works again immediately after file-only mode.
4. Preserve all other commands and shortcuts. Existing tests refer to Konsole although current keybindings launch /usr/bin/alacritty; investigate baseline mismatch and do not silently change terminal behaviour. Document any unrelated failing baseline checks.

### C. Declarative runners and favourites

Use pinned native options where available, otherwise programs.plasma.configFile."krunnerrc" with exact KConfig groups and types. Keep overrideConfig=false and writable configuration. Inventory installed runners from target metadata, including D-Bus runners, and map display names to exact IDs. Explicitly enable the following favourites and serialize their ordered list using the version-matched KRunner implementation:
1. Windows
2. Applications
3. Files (Baloo file search)
4. Web Search (verify the intended installed runner, e.g. web shortcuts, rather than guessing).

Explicitly disable these nine runners:
- Activities
- Browser History
- Color
- Date and Time
- Desktop Session
- Global Shortcuts
- Help Runner
- Konsole Profiles
- Software Centre

Keep unused runner entries documented in Nix comments, with actual false settings for disabled runners (commenting alone does not disable defaults). Declare other installed runners explicitly according to their existing distro defaults, preserving behaviour; do not enable optional runners merely because available. If a requested runner is absent, document it and avoid installing unrelated packages without justification. Verify exact favourite group/key, list encoding, order, and effective ranking in the UI; do not claim a guessed KConfig path is valid. If installed KRunner cannot persist the requested ordering, report limitation and seek owner guidance before substituting a different behaviour.

### D. Baloo

Declare via plasma-manager configFile.baloofilerc:
- [Basic Settings] Indexing-Enabled=true
- [General] only basic indexing=false

These keys are verified in upstream Baloo schema; confirm against installed KF6 version. Enable the corresponding file runner. Preserve existing included/excluded paths, hidden-folder settings and MIME exclusions. Do not expand indexing to network shares, vaults or all disks; do not purge existing index. Verify distro Baloo service and runner availability; use distro tooling only. Document initial indexing CPU/disk cost and asynchronous results. Verify filename and content search using a harmless temporary document with unique text inside an indexed directory.

## 5. Tests and migration

- Inspect scripts/check, scripts/check-static, scripts/check-assets.py, scripts/check-home-config.py, scripts/check-kubuntu, scripts/check-runtime-ownership and CI workflow before changes.
- Update launcher assertions in check-assets.py and check-home-config.py: no Wofi Meta+D command, correct general and file-only KRunner actions, preserve Wofi assets and window rules. Keep unrelated launcher checks intact.
- Assert script metadata, source pin, user-data location, enable flag, no native code/runtime additions, active numbered actions and cleared inactive/native actions for every host profile, Meta+Z uniqueness, preserved movement/navigation shortcuts, KRunner center, enabled/disabled runner values, ordered favourites, both Baloo settings.
- Exercise generated KConfig writer twice and migration from old shortcut entries, preserving unrelated settings and Wofi configuration. Check for duplicate KGlobalAccel bindings, including desktop ten and host profile transitions.
- Run repository formatter/lint and ./scripts/check; build/evaluate all three host configurations and existing four-flavour matrix; run applicable asset/configuration/runtime ownership checks according to repository scripts and CI. Record exact commands and outcomes. Do not claim tests ran if environment lacks Nix or a graphical session.
- Verify dependency diff contains only intended new input; inspect full diff and check no unrelated packages or native runtime changes.
- On authorised Kubuntu Plasma Wayland host/VM only: apply with repository workflow (home-only if prerequisites already provisioned), log out/in if needed, run ./scripts/check-kubuntu. Verify script loads, numbered keys and Meta+Z alternate nonadjacent desktops, startup/no-history and deleted desktop cases, move/follow and sequential navigation, no conflicts, KRunner center and both modes, favourites and disabled plugins in settings, filename and content matches after indexing, Wofi manual launch and styling. Repeat apply for convergence. Test all host workspace profiles where feasible. Report unavailable live tests as pending, never passed by CI.

## 6. Documentation and rollback

Update README shortcut table and relevant architecture, application-module, migration and validation documentation. Keep Wofi listed as installed; clarify KRunner is default shortcut launcher. Document upstream revision, plugin inventory, configuration ownership, file-indexing scope, runtime verification and any limitations. Correct only feature-related stale references.

Retain previous Home Manager generation and record existing managed KConfig keys/shortcut values before activation. Roll back via home-manager generations and previous generation activate, then log out/in; explicitly restore old native numbered bindings and Wofi Meta+D, remove/disable new script and Meta+Z/file-only actions, restore prior KRunner and Baloo settings where needed (overrideConfig=false can preserve keys). Do not reset all Plasma settings, delete index data or remove Wofi. Home Manager rollback does not revert apt packages. Document precise rollback steps based on actual implementation.

## 7. Review and delivery

After separate implementation authorization, make scoped commits on this feature branch. Review complete diff against kubuntu and this approved plan; use independent read-only review if available, otherwise label structured self-review and leave independent review pending. Resolve critical/high findings and rerun affected checks. Open implementation PR targeting kubuntu only after implementation and initial validation; include actual CI status, runtime acceptance gaps, upstream references and rollback. Do not merge or deploy physical hosts without owner approval.

Definition of done: all approved shortcuts work without conflicts, script pinned and data-only, KRunner centered with general/file-only modes, exact ordered favourites and nine disabled runners declaratively managed, both indexing settings enabled, Wofi fully preserved except old shortcut, all host checks pass or limitations explicitly reported, documentation and rollback complete. Planning-only delivery requires just this PLAN.md commit; no implementation changes.
