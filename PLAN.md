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


## Execution record — Phase 2 feasibility gate (2026-12-22)

Owner authorized implementation on this feature branch at `9a176245f882c96b301b9ef3f7431b43ee73712b`, using plan blob `b80718d0c1c4093425ade753d5ea40a60f88cf36`. Merge and live deployment remain unauthorized. The original scope above is unchanged.

### Implementation checklist

| Step | Status | Evidence |
| --- | --- | --- |
| 1. Verify native configuration | VERIFIED | Source-level verification only: KWin v6.6.4 schema, focus timer, pointer-enter logic and pinned plasma-manager writer inspected. No generated configuration or live settings tested. |
| 2. Establish compositor-level pointer movement | BLOCKED | Native action exists, but activation origin is not exposed by the scripting API; reliable event discrimination, final-target handling and runtime guards cannot be proven. |
| 3. Declarative integration and documentation | PENDING | Do not integrate a partial feature before resolving the feasibility gate. |
| Static/build verification and host scope | PENDING | No feature source changes to verify. |
| Live acceptance and rollback verification | BLOCKED | No target Wayland session available; deployment not authorized. |
| Final review | PENDING | Feature implementation has not proceeded. |

### Source inspection evidence

- Ubuntu Resolute archive lists `kwin-wayland` 4:6.6.4-0ubuntu1 ([package](https://packages.ubuntu.com/resolute/kwin-wayland)); actual installed versions and downstream patches on the three hosts remain unverified.
- [KWin v6.6.4 schema](https://github.com/KDE/kwin/blob/v6.6.4/src/kwin.kcfg#L87-L154), [pointer-enter logic](https://github.com/KDE/kwin/blob/v6.6.4/src/window.cpp#L2878-L2899), and [focus timer](https://github.com/KDE/kwin/blob/v6.6.4/src/workspace.cpp#L1640-L1658) confirm the proposed Windows keys and zero intentional delay. Preserve ClickRaise, focus-stealing prevention, SeparateScreenFocus and ActiveMouseScreen.
- Pinned plasma-manager [KWin module](https://github.com/nix-community/plasma-manager/blob/a19a2a029fa180911bd89c554dca1616e10f4c1d/modules/kwin.nix) has no equivalent dedicated window focus-policy option. Its [config writer](https://github.com/nix-community/plasma-manager/blob/a19a2a029fa180911bd89c554dca1616e10f4c1d/script/write_config.py#L106-L139) serializes strings, integers and lowercase booleans. Use the existing raw KConfig group if integration is subsequently approved.
- KWin [Zoom action](https://github.com/KDE/kwin/blob/v6.6.4/src/plugins/zoom/zoom.cpp#L114-L125) registers MoveMouseToFocus (Meta+F5), and [implementation](https://github.com/KDE/kwin/blob/v6.6.4/src/plugins/zoom/zoom.cpp#L548-L555) uses the current active window's frame center. [PlatformCursor](https://github.com/KDE/kwin/blob/v6.6.4/src/plugins/qpa/platformcursor.cpp#L24-L32) forwards QCursor positioning to the compositor pointer warp. This is source evidence, not a successful live warp.
- [KGlobalAccel component](https://github.com/KDE/kglobalacceld/blob/v6.6.4/src/component.h#L154-L176) exposes invokeShortcut. Candidate on-host invocation: `qdbus6 org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component.invokeShortcut MoveMouseToFocus`. Actual service registration, action availability and warp behavior NOT RUN. [Bug 522070](https://bugs.kde.org/show_bug.cgi?id=522070) documents the 6.7 Zoom-related regression and core relocation fix; this does not certify 6.6 behavior. Bug 514884 was not accessible during this inspection.
- [Workspace wrapper](https://github.com/KDE/kwin/blob/v6.6.4/src/scripting/workspace_wrapper.h#L30-L151) exposes read-only cursorPos and windowActivated(window), cursorPosChanged(), currentDesktopChanged(previous), but no activation-origin parameter or raw input event stream. [Wrapper implementation](https://github.com/KDE/kwin/blob/v6.6.4/src/scripting/workspace_wrapper.cpp#L39-L60) forwards the native signals. [Activation](https://github.com/KDE/kwin/blob/v6.6.4/src/activation.cpp#L223-L272) emits the same windowActivated signal without cause. A stationary mouse click and keyboard activation can produce the same observations; a taskbar click can activate a window outside the pointer. A geometry-only guard misses overlapping keyboard targets. The native [pointer input](https://github.com/KDE/kwin/blob/v6.6.4/src/pointer_input.cpp#L255-L323) handles button and motion events internally, but the inspected scripting wrapper does not expose them. Zero-delay focus is still scheduled by a timer. The [script D-Bus call](https://github.com/KDE/kwin/blob/v6.6.4/src/scripting/scripting.cpp#L349-L358) is asynchronous and the native action resolves the active window at execution, so stale requests are a potential race.
- [TabBox accept](https://github.com/KDE/kwin/blob/v6.6.4/src/tabbox/tabbox.cpp#L966-L991) activates the selected client after closing the switcher; this is not a script-visible keyboard-origin guarantee. Actual ordering and cancel behavior remain untested.
- Pinned [Nixpkgs Krohnkite recipe](https://github.com/NixOS/nixpkgs/blob/0239e8531fa85b5e6c75eb4bac462c20a9aae230/pkgs/kde/third-party/krohnkite/default.nix) confirms 0.9.11.1. The Codeberg tag and tree could not be accessed, so its pointer implementation is unverified. The current-version documentation correction is deferred with step 3; historical version references should remain historical.

### Verification record

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Source schema and serialization review | Exact Windows keys and values supported | Confirmed from pinned upstream source | PASS |
| Source review of pointer action and Wayland path | Compositor-native center operation | Found; runtime availability not established | PASS (source only) |
| Activation-cause discrimination | Distinguish mouse and keyboard even at identical cursor positions | Inspected interface lacks cause; geometry and motion heuristics cannot guarantee the contract | BLOCKED |
| Krohnkite pinned source inspection | Determine existing pointer support | Codeberg source inaccessible; recipe version confirmed only | BLOCKED |
| `nix fmt -- --ci`, `git diff --check`, `./scripts/check` | All pass; lock unchanged | NOT RUN; connector does not execute repository commands | NOT RUN |
| Targeted KConfig evaluation and all-host scope | Three desktop hosts only, HPC excluded | No feature configuration integrated | NOT RUN |
| `dpkg-query -W kwin-wayland`, `qdbus6 org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component.invokeShortcut MoveMouseToFocus` | Confirm actual installed version and native action behavior | No live Wayland session; action moves the pointer if available, so run only as an explicitly approved interactive diagnostic | NOT RUN |
| All live acceptance scenarios above, `scripts/check-kubuntu`, `journalctl --user -b` and rollback | Expected behavior on target hardware | No deployment or live tests authorized or executed | NOT RUN |

No acceptance criterion is claimed to pass from source inspection alone. No implementation code, dependency, lock, CI, shortcut, Ansible or HPC change has been made. The only change in this execution record is this plan documentation.

### Decision and alternatives (not approved)

Stop at the feasibility gate. The approved semantics cannot be guaranteed by the inspected focus/position-only scripting interface. No geometry-only or time-window heuristic is accepted as an exact implementation.

1. Preserve exact scope: obtain a supported compositor-level activation-origin/keyboard-navigation hook, or evidence of an existing supported API that provides equivalent guarantees, and validate on a separately authorized Wayland test session. No compiled extension, native runtime replacement or privileged workaround is authorized.
2. Explicitly amend scope to native immediate focus-follows-mouse only; keep manual MoveMouseToFocus as an optional existing shortcut. This is a reduced feature, not the approved full behavior.
3. Explicitly amend scope to selected keyboard navigation integrations with known origins, accepting that other activation paths will not automatically center. Requires reviewing the existing shortcuts/scripts and validating the native action on the target. No duplicate shortcut registration or silent scope reduction.

These alternatives have been assessed from source only, not runtime-tested. Await owner decision before further feature changes. Final outcome: BLOCKED.


## Execution record — Option A continuation (2026-12-22)

Owner selected continued full-scope feasibility investigation at `470b5ab3425066328dc99c10f86217d20811141a`. The approved behavior, runtime ownership, dependency restrictions, and acceptance criteria remain unchanged. No merge or deployment is authorized.

### Additional source evidence

- The archived [initial KDE bug 514884 report](https://www.mail-archive.com/kde-bugs-dist%40kde.org/msg1134542.html) and [January](https://mail-archive.com/kde-bugs-dist%40kde.org/msg1134857.html) and [April 2026](https://www.mail-archive.com/kde-bugs-dist%40kde.org/msg1165906.html) comments describe the same missing automatic keyboard-origin pointer-centering feature. The direct Bugzilla page remained inaccessible; the archive does not establish its current status. The [2023 fork-stable change](https://www.mail-archive.com/kde-doc-english%40kde.org/msg23936.html) added MouseFollowsFocus via native C++ changes, not a supported option in v6.6.4. Replacing or patching the distro compositor is outside scope.
- Upstream [bug 522070](https://bugs.kde.org/show_bug.cgi?id=522070) is resolved fixed: the action was moved out of the Zoom effect in master and Plasma/6.7. This repairs action availability, not automatic activation-origin handling. At inspected upstream master `b7ae169f16711eaee47f8b644d6ace004fd2803d`, the [schema](https://github.com/KDE/kwin/blob/b7ae169f16711eaee47f8b644d6ace004fd2803d/src/kwin.kcfg) still has no MouseFollowsFocus entry, the [workspace wrapper](https://github.com/KDE/kwin/blob/b7ae169f16711eaee47f8b644d6ace004fd2803d/src/scripting/workspace_wrapper.h) still exposes windowActivated(window) without cause and cursorPos read-only, and [useractions.cpp](https://github.com/KDE/kwin/blob/b7ae169f16711eaee47f8b644d6ace004fd2803d/src/useractions.cpp) registers MoveMouseToFocus in core. No evidence that upgrading alone solves the approved behavior; no upgrade proposed.
- In v6.6.4, [InputRedirection](https://github.com/KDE/kwin/blob/v6.6.4/src/input.h#L185-L245) has internal last-input-handler, key, button and modifier information, but the inspected [JS/QML script exports](https://github.com/KDE/kwin/blob/v6.6.4/src/scripting/scripting.cpp) do not expose that object. The [KWin D-Bus interface](https://github.com/KDE/kwin/blob/v6.6.4/src/dbusinterface.h#L40-L102) likewise provides no activation-origin API. [QML DBusCall](https://github.com/KDE/kwin/blob/v6.6.4/src/scripting/dbuscall.h) is an asynchronous method-call wrapper, not an input event subscription.
- [Scripted effects](https://github.com/KDE/kwin/blob/v6.6.4/src/scripting/scriptedeffect.cpp#L256-L300) expose the effects handler. [EffectsHandler](https://github.com/KDE/kwin/blob/v6.6.4/src/effect/effecthandler.cpp#L225-L255) emits mouseChanged on position, button and modifier changes (event-driven in this source despite older documentation mentioning polling). It still forwards windowActivated without cause and lacks an exported general key-event/activation correlation hook. TabBox notifications do not supply a commit-origin field; input grabs would interfere with normal interaction. The effect JS globals also do not expose the ordinary script callDBus helper. Do not introduce an additional effect as a heuristic workaround.
- [KGlobalAccel Component](https://github.com/KDE/kglobalacceld/blob/v6.6.4/src/component.h#L154-L176) exposes global shortcut pressed/repeated/released notifications with component, shortcut and timestamp, not activation origin or final target. [invokeShortcut](https://github.com/KDE/kglobalacceld/blob/v6.6.4/src/component.cpp#L185-L204) emits the same pressed event. Even a signal subscriber would not cover all keyboard-driven client activation or reliably identify the final target; replacing or duplicating shortcuts is not a full-scope solution.
- Concrete counterexample, all v6.6.4: Plasma [Task.qml](https://github.com/KDE/plasma-desktop/blob/v6.6.4/applets/taskmanager/qml/Task.qml#L265-L268) keyboard handlers and [tap handler](https://github.com/KDE/plasma-desktop/blob/v6.6.4/applets/taskmanager/qml/Task.qml#L418-L422), plus [Meta+number activation](https://github.com/KDE/plasma-desktop/blob/v6.6.4/applets/taskmanager/qml/main.qml#L529-L539), converge on [TaskTools.activateTask](https://github.com/KDE/plasma-desktop/blob/v6.6.4/applets/taskmanager/qml/code/TaskTools.js). For an inactive ordinary task, [WaylandTasksModel::requestActivate](https://github.com/KDE/plasma-workspace/blob/v6.6.4/libtaskmanager/waylandtasksmodel.cpp#L1005-L1028) sends set_state(active, active). The [KWin protocol handler](https://github.com/KDE/kwin/blob/v6.6.4/src/wayland/plasmawindowmanagement.cpp#L695-L699) emits activeRequested(bool), and [Window](https://github.com/KDE/kwin/blob/v6.6.4/src/window.cpp#L1847-L1851) calls activateWindow(this, true). Neither request carries an input-origin argument. Keyboard and pointer paths must have different warp outcomes under this plan, but the script-visible activation has no causal information. Recent input, modifier state, geometry and shortcut timestamps cannot guarantee correct classification of delayed or interleaved requests.
- Codeberg tag 0.9.11.1 remains inaccessible; bug 522070 reports Krohnkite's use of the native action, but is not evidence of the exact pinned implementation. No unverified mirror was substituted.

### Continued feasibility verification

| Check | Result | Evidence |
| --- | --- | --- |
| Native setting in deployed upstream version and inspected master | BLOCKED | No matching setting in either inspected schema. |
| JS/QML activation-origin API | BLOCKED | Wrapper and exports lack causal metadata. |
| Scripted effect alternative | BLOCKED | Extra pointer/modifier state is not activation origin; no complete keyboard hook. |
| Global shortcut notification alternative | BLOCKED | No final target/origin guarantee or universal coverage. |
| Task-manager activation counterexample | PASS (source analysis only) | Keyboard and pointer activation converge on the same origin-free protocol request. |
| Pinned Krohnkite source | BLOCKED | Codeberg inaccessible. |
| Native action availability, signal ordering, mixed scale, grabs and all live acceptance | NOT RUN | No target session available or deployment authorized. |
| Static/build and generated configuration checks | NOT RUN | No feature source change; no repository execution through connector. |

The previous implementation checklist remains unchanged: step 1 VERIFIED (source only), step 2 BLOCKED, step 3 and final/static checks PENDING, live acceptance BLOCKED. All live acceptance criteria remain unverified. No functional source, lock, dependency, shortcut, CI, Ansible or HPC change.

### Decision

Full scope remains blocked under the existing constraints. A supported upstream solution needs to preserve activation provenance through asynchronous requests (including task-manager activation), expose a committed target or implement the warp atomically in the compositor, and handle grabs, lock, modal and desktop-switch guards. A new native patch, alternate runtime, or narrowed feature is not authorized. The next viable full-scope path is evidence of a supported upstream implementation or API in a Kubuntu-provided KWin version, followed by separately authorized live validation. No upstream issue was filed or modified. No scope amendment requested or assumed. Final outcome: BLOCKED.

## Owner-approved scope amendment — native focus follows mouse only (2026-12-22)

The owner explicitly requested implementation of only focus follows mouse for now. This supersedes the earlier requirement to deliver automatic pointer centering in this implementation increment; the original requirements and feasibility findings remain above for future work. Merge and deployment remain unauthorized.

- Implement native FocusFollowsMouse, DelayFocusInterval=0 and AutoRaise=false for the three desktop hosts. Preserve existing screen-focus settings, click-to-raise, focus-stealing prevention, shortcuts, rules and desktop history.
- Defer all automatic pointer-centering requirements and associated script tests. Do not introduce any script, dependency, lock change, CI change or HPC configuration change. Do not use scripts/check-home-config.py.
- Document behavior and rollback in README and architecture/validation notes. The current pinned Krohnkite recipe is 0.9.11.1; historical validation references remain unchanged.

### Current implementation checklist

| Step | Status | Evidence |
| --- | --- | --- |
| Native configuration compatibility | VERIFIED | Prior pinned-source inspection above. |
| Native declarative integration | IMPLEMENTED — UNVERIFIED | Three keys added to existing shared Windows group; no other configuration changed. |
| Automatic pointer centering | PENDING | Deferred by owner; prior feasibility blocker retained. |
| Documentation | IMPLEMENTED — UNVERIFIED | README, architecture and validation notes updated. |
| Static/build and targeted evaluation | PENDING | NOT RUN through connector; existing CI and developer commands below. |
| Live acceptance and rollback | BLOCKED | No deployment authorized; no target session available. |

### Verification and acceptance for this increment

Source review confirms the shared desktop module is imported through home/common.nix for all three desktop hosts; bmrc-hpc uses a separate composition and imports only the desktop theme, not the shared desktop module. This is not a Nix evaluation. Run from repository root: nix fmt -- --ci; git diff --check; ./scripts/check. For each desktop host, inspect with nix eval --json .#homeConfigurations.HOST.config.programs.plasma.configFile.kwinrc.Windows (replace HOST); verify the three values and retained screen-focus keys. Verify HPC exclusion through its separate composition and existing flake checks. These commands are NOT RUN here. After separate deployment authorization, test hover focus without automatic raising, ordinary mouse interaction, existing keyboard navigation (without requiring centering), desktop switching, mixed-scale outputs, modal dialogs, fresh login and rollback on all available desktop hosts. All live acceptance remains NOT VERIFIED. No automatic pointer-centering acceptance is claimed. Final outcome for this increment: IMPLEMENTED BUT NOT FULLY VERIFIED.
