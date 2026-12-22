# PLAN.md — Sway-like window focus and pointer navigation

## Status and scope

- Base branch: `kubuntu`
- Base commit: `0becf332060e8e5379b006ef12719ebbaa7a8c61`
- Feature branch: `feat/sway-like-window-focus`
- Owner approved the requirements and creation of this plan. Implementation, merge and live deployment are not yet authorized.
- Replace the inherited root plan on this feature branch only.

## Approved behavior

1. Moving the pointer into a focusable window focuses it immediately, without an intentional delay or automatic raising.
2. Non-pointer window navigation moves the pointer to the center of the newly focused window. This applies to all navigation, not just Krohnkite: directional and sequential focus, Alt+Tab, desktop switching, move-and-follow, and other explicit keyboard-driven activation.
3. Ordinary mouse-driven focus must not recenter the pointer. Preserve normal click, drag, menu, launcher and modal-dialog interactions.
4. Apply to workstation-orcrb, laptop-xps and laptop-xps-2in1; exclude bmrc-hpc.
5. Do not use, modify, revive or add CI calls to scripts/check-home-config.py.

## Repository findings

- home/desktop/default.nix enables plasma-manager with overrideConfig=false and owns kwinrc Windows and Script-krohnkite settings. SeparateScreenFocus=true and ActiveMouseScreen=false are currently declared; preserve them unless source and runtime evidence establish a necessary change.
- home/desktop/kwin/keybindings.nix binds KrohnkiteFocusNext/Prev to Meta+J/K and directional focus to Meta+Arrow. Alt+Tab and Meta+Ctrl+S use native Walk Through Windows. Preserve all bindings.
- home/desktop/kwin/workspaces.nix owns virtual desktop profiles; desktop-auto-back-and-forth.nix and move-follow.nix implement additional desktop navigation. Do not duplicate their shortcut registration or history tracking.
- home/desktop/extensions.nix installs Krohnkite as a data-only user KWin package from pkgs.kdePackages.krohnkite. The locked Nixpkgs revision 0239e8531fa85b5e6c75eb4bac462c20a9aae230 packages version 0.9.11.1; docs/validation.md still references 0.9.9.2. Verify and correct the relevant version note.
- plasma-manager is pinned at a19a2a029fa180911bd89c554dca1616e10f4c1d.
- AGENTS.md requires Kubuntu ownership of KWin, Plasma, Qt and KF6, and declarative user settings through Home Manager. No additional desktop runtime or native Nix plugin may be injected.
- scripts/check runs supported static checks and nix flake check without changing flake.lock. The old snapshot diagnostic scripts/check-home-config.py is explicitly out of scope.

## Implementation design and feasibility gate

### 1. Verify native configuration

Inspect the pinned plasma-manager KWin module and Kubuntu KWin 6.6 source (including the actual target package version where available). Confirm the serialization and semantics of FocusPolicy=FocusFollowsMouse, DelayFocusInterval=0 and AutoRaise=false in kwinrc [Windows]. Prefer supported native plasma-manager options when equivalent; otherwise use programs.plasma.configFile.kwinrc.Windows. Explicitly manage these values because overrideConfig=false preserves unspecified settings. Do not change click-to-raise or focus-stealing prevention without evidence and owner approval.

### 2. Establish compositor-level pointer movement

Prefer a supported native KWin mouse-follows-focus option if available in the deployed version and if it meets the approved semantics. Otherwise investigate a single data-only KWin script under home/desktop/kwin/ and import it from home/desktop/default.nix, following existing XDG package conventions.

Candidate mechanism: KWin's MoveMouseToFocus global action, invoked via its supported shortcut/D-Bus interface from the compositor integration. Verify the exact action identifier, invocation API, Wayland support, center geometry, activation timing and availability in KWin 6.6. Inspect pinned Krohnkite source for existing pointer support, but do not assume it exists or patch Krohnkite as the primary solution: the scope includes native and other script-driven navigation.

References for investigation:
- https://invent.kde.org/plasma/kwin/-/tree/v6.6.0
- https://github.com/NixOS/nixpkgs/blob/0239e8531fa85b5e6c75eb4bac462c20a9aae230/pkgs/kde/third-party/krohnkite/default.nix
- https://codeberg.org/anametologin/Krohnkite
- https://bugs.kde.org/show_bug.cgi?id=514884
- https://bugs.kde.org/show_bug.cgi?id=522070 (reported regression in KWin 6.7; verify applicability, do not assume 6.6 is unaffected)

Prove that the mechanism can distinguish pointer-driven focus from non-pointer navigation, or safely avoid warping when the pointer is already inside the selected window. The latter alone is insufficient if keyboard navigation must center a pointer already inside an overlapping target; explicitly test that case. Do not claim exact behavior if the scripting API cannot distinguish activation causes. Verify actual signal ordering and avoid focus oscillation, repeated warps, stale queued actions, and recentering on intermediate Alt+Tab selections. Do not add a focus delay to hide races.

For workspace changes, wait for the final valid active window on the destination desktop, not a stale or hidden window. Empty desktops should leave the pointer unchanged. Exclude desktop surfaces, docks, tooltips, menus and other non-window targets; handle legitimate floating windows and modal dialogs without breaking interaction. Avoid warping during pointer grabs, dragging, locking or interactive move/resize. Use compositor coordinates and verify mixed-scale multi-output behavior.

If native support or the script API cannot reliably meet the approved semantics on Wayland, stop and report the blocker with tested alternatives and tradeoffs for owner approval. Do not silently narrow scope to Krohnkite, substitute X11 tools, introduce virtual input devices, privileged daemons, polling, or a compiled KWin extension. No new dependency or lock update without explicit justification and approval.

### 3. Declarative integration

- Make the smallest coherent change to the shared desktop module; keep the existing Windows settings and shortcuts unless a verified conflict requires a documented adjustment.
- If a script is necessary, package only metadata and JS/QML assets through xdg.dataFile under kwin/scripts, enable its plugin through kwinrc, and preserve distro runtime ownership. Keep source reviewable and deterministic; use fail-closed checks for any necessary pinned-source patch.
- Keep existing desktop history, window rules, layouts, launcher behavior and host profiles intact. No Ansible or HPC changes are expected.
- Document behavior, limitations and recovery in README.md and relevant architecture/validation notes.

## Validation

### Static and build checks

Use nix fmt (or nix fmt -- --ci for checking), git diff --check and ./scripts/check. Preserve flake.lock. Evaluate/build all managed host configurations using the existing flake checks. If a script is introduced, add narrowly scoped tests for its event/guard logic and package metadata using the supported static test infrastructure; mock compositor calls only to test logic, not to claim Wayland functionality. Use targeted evaluation or generated KConfig inspection for the new settings without reviving deprecated snapshot diagnostics. Verify desktop scope and HPC exclusion. Do not use scripts/check-home-config.py.

### Live acceptance (Kubuntu Plasma Wayland)

After separately authorized deployment on a provisioned test host using scripts/apply HOST --home-only and fresh login, run scripts/check-kubuntu and inspect journalctl --user -b. Verify actual installed KWin version and effective kwinrc values.

| Scenario | Expected result |
| --- | --- |
| Move pointer between tiled or floating windows | Immediate focus; no recentering or automatic raise |
| Meta+J/K and all four Meta+Arrow directions | Selected window gains focus; pointer centers once |
| Alt+Tab / Meta+Ctrl+S | Final selected window receives focus and pointer; cancel does not cause unwanted warp |
| Keyboard focus into overlapping window already containing pointer | Pointer centers as requested, without focus oscillation |
| Numbered desktops, next/previous, Meta+Z and move-and-follow | Pointer centers on final focused window when one exists |
| Empty desktop or no eligible window | No invalid warp or error |
| Rapid repeated navigation | Final focus and pointer agree; no stale warps or loops |
| Multiple monitors and mixed scaling | Correct target center in compositor coordinates; no unintended output switch |
| Click, drag, resize, menus, launchers, pinentry, lock/unlock | Normal interaction; no unsolicited recentering or focus theft |
| Fresh login and repeated activation | Settings persist; no duplicate shortcuts or script instances |
| Existing layouts, shortcuts, window rules and desktop history | No regression |

Test on all three desktop hosts where available; record unavailable hardware/session checks as unverified. CI and mocked tests cannot certify actual compositor input behavior.

## Rollback and completion

Record previous effective values before activation. Revert the feature commit or restore the previous Home Manager generation; because overrideConfig=false can retain removed KConfig keys, explicitly restore prior focus policy/delay/raise values and disable any new script plugin if needed. Remove only the feature's managed script link if still present, then log out/in. Verify normal focus and navigation. Do not alter native KWin packages.

Review the final diff, report executed and unexecuted checks, document compatibility evidence and any residual limitations. No merge or live deployment without separate authorization.
