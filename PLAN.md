# PLAN.md — Desktop immediate paste (Klipper, Emojier and Vicinae/rbw)

## Status and scope

- Base branch: `kubuntu`
- Base commit: `d7f837f1fe18c6c5378b263fdad2256bd0016a96`
- Feature branch: `feat/desktop-auto-paste`
- Owner approved the requirements and creation of this feature branch and plan. Implementation was explicitly authorized on 2026-12-22; merge and live deployment remain separately unauthorized.
- Replace the inherited root plan on this feature branch only; preserve the prior plan and history on kubuntu.

## Approved behavior

1. Selecting an entry in KDE Klipper immediately pastes it into the intended application without an additional manual paste shortcut.
2. Selecting an emoji in KDE Emojier closes the picker and pastes the selection into the intended application.
3. Use vasi/kde-auto-paste for these two sources only. Retain its upstream Shift+Insert keyboard mechanism through the RemoteDesktop portal, including explicit first-use keyboard approval and persistent approval where supported.
4. Independently enable or configure the existing Vicinae Bitwarden (rbw) "Paste to Frontmost App" functionality using native Vicinae and extension settings/options where available. Do not route Vicinae or credentials through kde-auto-paste, add Vicinae to its source detection, or introduce a new clipboard watcher or keyboard injection mechanism for Vicinae.
5. Apply to workstation-orcrb, laptop-xps and laptop-xps-2in1; exclude bmrc-hpc.
6. Preserve ordinary copy-only actions, clipboard privacy, existing shortcuts, window management and desktop ownership. Never auto-submit credentials or paste on ordinary clipboard changes.

## Repository findings

- AGENTS.md defines Kubuntu 26.04 LTS (Resolute), distro-owned Plasma/KWin/Qt/KF6/portals and Home Manager ownership of user applications, declarative preferences and services. No additional Nix-built native extension may be loaded into distro Plasma; Panel Colorizer is the sole existing exception. A standalone Python process and data-only KWin JavaScript communicating over the session bus are compatible in principle, subject to runtime verification.
- flake.nix composes all three desktop hosts through home/common.nix and home/desktop/default.nix. bmrc-hpc is separately composed and must not acquire the service, package or graphical dependencies.
- home/desktop/default.nix enables plasma-manager with overrideConfig=false. The recently merged native focus policy is FocusFollowsMouse, DelayFocusInterval=0, AutoRaise=false, SeparateScreenFocus=true, ActiveMouseScreen=false. Preserve it; it makes correct destination tracking particularly important.
- home/desktop/extensions.nix and flake.nix establish pinned data-only extension patterns. home/desktop/startup.nix owns a narrow Plasma environment exception and a distro qdbus shim; do not extend either to introduce new runtime paths.
- home/desktop/vicinae.nix already enables the NixGL-wrapped Vicinae package, graphical-session.target user service, rbw, extension provider preference rbwPath, and clipboard preference ignorePasswords=true. Preserve the SSH agent setup and VICINAE_WL_COPY environment.
- Vicinae is pinned at ed0e22a9e3466d5fb8020d53b408cbe2ec183184; vicinae-extensions at c27cc657ec6a16f24c8b202bfbd3d9c600fdf632.
- patches/vicinae-bitwarden-sensitive-clipboard.patch changes copy actions to a single wl-copy --sensitive offer, passing credentials over stdin rather than command arguments. It deliberately avoids an intermediate unmarked offer. It does NOT change the native paste branch (Clipboard.paste(value)). Therefore copy privacy cannot be assumed to prove paste privacy.
- scripts/check runs scripts/check-static in the pinned dev shell and nix flake check, with lock-file immutability and git diff --check. The flake builds all selected host configurations. scripts/check-kubuntu is the read-only on-host checker. Do not revive the deprecated configuration snapshot checks or scripts/check-home-config.py.

## Upstream findings and source pin

kde-auto-paste: https://github.com/vasi/kde-auto-paste

Pinned vendored revision: 0bab93dfe231b79fb53ad913020de76e00473112. BSD-2-Clause license. The exact upstream revision is preserved under home/desktop/kde-auto-paste with provenance in UPSTREAM.md; no moving branch or login-time network fetch is used.

- [README](https://github.com/vasi/kde-auto-paste/blob/0bab93dfe231b79fb53ad913020de76e00473112/README.md): Plasma Wayland, dbus-python, PyGObject, first-use consent, Klipper and Emojier support.
- [auto_paste.py](https://github.com/vasi/kde-auto-paste/blob/0bab93dfe231b79fb53ad913020de76e00473112/auto_paste.py): subscribes to org.kde.klipper /klipper clipboardHistoryUpdated; recognizes org.kde.plasmashell with localized Clipboard Popup caption and org.kde.plasma.emojier; uses asyncio and GLibEventLoop; handles one pending paste at a time. Waits for a non-source window, obtains keyboard permission, waits for the selected target to settle for 100 ms, sends Shift+Insert with 30 ms intervals and checks target identity before each event; releases held keys on interruption.
- [support/focus.js](https://github.com/vasi/kde-auto-paste/blob/0bab93dfe231b79fb53ad913020de76e00473112/support/focus.js) and [support/kwin_scripts.py](https://github.com/vasi/kde-auto-paste/blob/0bab93dfe231b79fb53ad913020de76e00473112/support/kwin_scripts.py): load a data-only focus watcher through org.kde.KWin /Scripting and unload it on shutdown. The watcher reports window class, caption, identity and window flags to ca.vasilevsky.AutoPaste. Emojier uses a separate temporary close script.
- [support/keyboard_portal.py](https://github.com/vasi/kde-auto-paste/blob/0bab93dfe231b79fb53ad913020de76e00473112/support/keyboard_portal.py): requests keyboard-only RemoteDesktop access, persist_mode=2, caches the restore token at `$XDG_CACHE_HOME/kde-auto-paste/restore_token` (default ~/.cache), writes it via a temporary file and atomic replacement, and handles portal session closure. Permission denial is a failure, not authorization to bypass the portal.
- [install.py](https://github.com/vasi/kde-auto-paste/blob/0bab93dfe231b79fb53ad913020de76e00473112/install.py): imperatively writes auto-paste.service, PartOf=graphical-session.target, After=plasma-kwin_wayland.service plasma-plasmashell.service, WantedBy=plasma-workspace.target, Restart=on-failure, RestartSec=3. Do not run this installer.

Vicinae/rbw pinned source:
- [Extension manifest](https://github.com/vicinaehq/extensions/blob/c27cc657ec6a16f24c8b202bfbd3d9c600fdf632/extensions/bitwarden/package.json) exposes only rbwPath as an extension-level preference. There is no verified extension setting to make paste the default action.
- [Browse Vault](https://github.com/vicinaehq/extensions/blob/c27cc657ec6a16f24c8b202bfbd3d9c600fdf632/extensions/bitwarden/src/browse-vault.tsx) already exposes a "Paste to Frontmost App" section with Paste Password, Paste Username and Paste TOTP Code. performAction(..., "paste") calls Clipboard.paste(value) then closeMainWindow(). The Copy to Clipboard section is currently first. Do not assume a native setting exists to reorder actions or set the default; investigate the pinned Vicinae application.

## Implementation design and feasibility gates

### 1. Verify native interfaces and runtime compatibility

- Inspect the pinned Nixpkgs and Home Manager sources and the Kubuntu 26.04 packages/Plasma 6.6 interfaces. Verify the Python version, dbus-python, PyGObject including gi.events.GLibEventLoop and GLibUnix, GLib typelib availability and isolated runtime closure. Test imports with the exact interpreter used by the service.
- Verify distro KWin's loadScript/unloadScript/run and windowActivated/activeWindow/internalId APIs, localized Klipper popup detection and clipboardHistoryUpdated behavior (including selecting the first/current item). Verify the KDE RemoteDesktop backend supports keyboard-only SelectDevices, Start, NotifyKeyboardKeysym and restoration on the actual Wayland session. Inspect portal versions and existing systemd targets, not guessed service names.
- Check whether a package already exists at the pinned Nixpkgs revision. If appropriate, use it only after confirming equivalent upstream source, runtime and license. Otherwise package the exact approved source with a dedicated Nix Python environment and preserve support/ layout including JS assets. No pip install, mutable checkout, network fetch at login, global GI/Qt paths, sudo, ydotool, kdotool, uinput or replacement desktop stack.
- Verify that focus follows mouse, Krohnkite and popup dismissal do not cause wrong-window paste. Upstream selects the first non-source window after the popup; it does not explicitly remember the pre-popup destination and waits without a timeout. It also relies on clipboard-history notifications while the source is focused. These are potential races, not proven guarantees. Verify cancellation, first-use permission dialog focus, changed clipboard contents, rapid selections, target closure, lock/logout and failure recovery. A delayed or wrong-window paste is not acceptable. If upstream cannot meet safe behavior, report the exact failure and propose a minimal upstream-compatible guard or alternative for owner approval before changing semantics.
- Do not silently substitute Ctrl+V for Shift+Insert or promise universal app compatibility. Test terminal and GUI applications separately.

### 2. Declarative kde-auto-paste integration

- Prefer a native Home Manager module if one exists at the pin; otherwise add home/desktop/klipper-auto-paste.nix, imported by home/desktop/default.nix. Keep both Klipper and Emojier enabled. Do not change their global shortcuts, KConfig history settings or normal clipboard behavior.
- Prefer the repository's existing explicit pinned non-flake input pattern for the upstream source (flake.nix plus the minimal corresponding flake.lock addition), or a fixed-output fetch in the dedicated module if that avoids unnecessary flake inputs. Record the choice, revision and hash. Only add the dependency needed for this feature; no unrelated lock refresh or stateVersion change.
- Package the helper and its Python dependencies in a self-contained Nix closure, with JS assets available beside the support modules. Include the license and retain upstream provenance. Do not put Python/GLib paths into Plasma's global environment or modify the native extension startup script.
- Declare one Home Manager systemd user unit (prefer upstream name auto-paste.service), mirroring verified Plasma startup and shutdown ordering. Use an absolute ExecStart pointing to the pinned interpreter and packaged entry point. Tie the service to the graphical session and Plasma workspace target, and ensure it is not started on HPC or non-Wayland sessions. Verify the exact Home Manager unit option syntax and target semantics. Use bounded failure handling; avoid repeated permission dialogs or restart storms. Ensure stop/restart/logout unloads the named KWin scripts and releases keys.
- Do not invoke install.py, run systemctl enable from activation scripts, overwrite an unmanaged unit silently, or create a second instance. Check for an existing manual installation and document migration/recovery if present.
- Portal approval must remain user-controlled. Keep the token in private writable cache, never Nix store, Git, logs or declarative settings. Verify permissions, revocation and behavior when a token expires, is absent or is rejected. No credentials or clipboard payloads in logs. No new system-level services or APT changes are expected; report any verified missing distro prerequisite before proposing a narrowly scoped Ansible change.

### 3. Native Vicinae/rbw integration (independent of kde-auto-paste)

- Inspect Vicinae at its pinned revision: settings schema, provider/action preferences, native Clipboard.paste implementation and Wayland backend, frontmost-window restoration, any native permission prompts and action ordering/shortcut support. Confirm exact preference keys and value types before adding settings to home/desktop/vicinae.nix. Do not invent a setting, update Vicinae or extension pins without approval, or change the extension's action code to emulate a nonexistent preference.
- If an existing native setting enables or prioritizes "Paste to Frontmost App", use it declaratively, with explicit paste actions for password, username and TOTP and copy-only actions still available. If no setting is available, document the existing native actions and how to select them. Report the limitation if making paste the default is not possible with supported settings; do not implement a custom fallback.
- Verify the existing Clipboard.paste path works on Kubuntu Wayland, restores the intended frontmost application (including the rbw unlock/pinentry flow), and never auto-submits. The existing sensitive-copy patch does not cover this path. Inspect whether native paste creates an unmarked clipboard offer, retains the secret in Klipper or Vicinae history, or exposes it in logs/arguments. Test with disposable dummy credentials, never a real vault secret. Preserve wl-copy --sensitive, VICINAE_WL_COPY, providers.clipboard.preferences.ignorePasswords and rbwPath. If the native paste path cannot meet the existing privacy boundary, stop that portion and report the blocker; do not bypass privacy with another injection or clipboard mechanism.
- Do not connect Vicinae to kde-auto-paste, extend the helper's clipboard-source recognition, add new credential monitoring, or alter the existing sensitive-copy patch merely to force paste. Confirm no duplicate paste when both applications are running.

### 4. Documentation and scope

- Update README.md and relevant docs/validation.md or the existing desktop runbook with feature behavior, first-use portal consent, Shift+Insert limitations, service diagnostics, disable/revoke/rollback steps, native Vicinae action usage and any unsupported default-action setting.
- Keep host-specific changes, Plasma settings, existing shortcuts, launcher behavior, native KDE binaries, SSH agent configuration and HPC composition unchanged unless a verified conflict is separately approved.
- Review the diff for the smallest coherent change and document the exact pin, package/runtime choice and native Vicinae setting (if any).

## Validation

### Static and build checks

- Inspect pinned source and service unit; verify Python import and syntax checks, packaged support JS and license, and source hash. Add focused tests for any new packaging or logic using the existing supported test infrastructure; mocks do not certify Wayland behavior.
- Verify generated unit and its session ordering, ExecStart, restart behavior and desktop-only scope with targeted Nix evaluation and unit inspection. Verify no service/package in bmrc-hpc, no extra native Plasma runtime paths, no unrelated lock changes and no duplicate desktop service.
- Verify native Vicinae configuration against its actual pinned schema and preserve existing sensitive-copy patch and tests. Do not add a preference that the application ignores.
- Run nix fmt (or nix fmt -- --ci for checking), git diff --check and ./scripts/check after the deliberate dependency addition. The latter runs static checks and nix flake check without changing the lock; all host activation packages must build. Do not revive scripts/check-home-config.py or deprecated preference snapshot checks.
- If any system prerequisite changes are approved, also run the applicable Ansible syntax/lint/check-mode checks. Do not claim a live test from static or mocked results.

### Live acceptance (separately authorized deployment)

Use a provisioned Kubuntu Plasma Wayland host or VM; record actual Plasma/KWin/portal versions. If no system changes are needed, use `./scripts/apply HOST --home-only` only after deployment authorization and prerequisite verification. Otherwise use the normal apply workflow. Fresh login, run `./scripts/check-kubuntu`, inspect `systemctl --user status auto-paste.service` and `journalctl --user -u auto-paste.service -b` without logging clipboard data.

| Scenario | Expected result |
| --- | --- |
| Klipper history via existing keyboard shortcut; select by keyboard and mouse | Exactly one paste into intended application; no extra paste key |
| First/current and older history entries; Unicode and multiline text | Correct selected content, including repeated selection where upstream supports it |
| Emojier selection by keyboard/mouse | Picker closes and selected emoji is pasted once |
| Open and cancel either picker; ordinary copy/paste | No unsolicited paste; clipboard history behavior unchanged |
| Initial portal consent, approval, denial/cancel, revocation | Explicit user control; no bypass, unexpected delayed paste or prompt loop |
| Restart, logout/login, reboot, token restore | One session-bound helper; remembered permission where supported; no stale scripts or held keys |
| Rapid selection, target closes, focus changes, lock/unlock, clipboard changes | No wrong-window or stale paste; no stuck modifiers; report upstream limitations |
| Focus-follows-mouse, tiled/floating windows, multi-output and mixed scaling | Correct target; no change to KWin focus or layout policy |
| Kate, Firefox, Konsole and other representative Wayland/XWayland clients | Verify Shift+Insert compatibility; document exceptions rather than silently changing key sequence |
| Vicinae native Paste Password/Username/TOTP with disposable credentials | Intended frontmost app receives field once, no auto-submit, no kde-auto-paste involvement |
| Vicinae native copy actions and paste privacy | Sensitive copies remain marked; neither history retains dummy secrets; no secret in logs/arguments |
| Vicinae rbw locked vault, unlock/pinentry, cancel, focus change | No paste to pinentry, launcher or unintended app; normal unlock flow |
| Repeated activation and both helpers running | Idempotent service configuration; no duplicate pastes or regressions |
| bmrc-hpc | No desktop helper, graphical service or dependency introduced |

Test on all three desktop hosts where available, including touchscreen selection on laptop-xps-2in1 where applicable. Record unavailable host/VM tests as unverified. CI cannot certify portal approval, focus, clipboard privacy or real keyboard injection.

## Rollback and completion

- Before activation, record any pre-existing auto-paste unit and portal permission state, and the effective Vicinae settings without secret values.
- Stop/disable the feature user service for immediate recovery; use the normal Home Manager rollback or revert the feature configuration to remove its managed unit and source. Verify the KWin focus/emoji-close scripts are unloaded (only remove feature-owned scripts if cleanup failed). Log out/in if needed; do not alter native KWin packages.
- Revoke the helper's keyboard permission through the supported portal controls where available; remove only its cached restore token if explicitly desired. Deleting the token alone is not proof of portal revocation.
- Revert only feature-specific Vicinae settings, preserving the existing sensitive-copy patch, provider preferences, rbw and SSH agent integration. Do not clear the user's vault or unrelated clipboard state.
- Verify ordinary Klipper/Emojier selection, manual paste, Vicinae copy actions and desktop focus still work.
- Report source-level evidence, implementation changes, executed/unexecuted checks, live results and any blockers. No merge or live deployment without separate authorization.

## Execution record

Implementation authorized 2026-12-22. The following changes were made on this feature branch only; no merge or deployment was performed.

### Owner-approved clarification

- The owner approved a fail-closed destination guard that remembers the pre-picker application and cancels instead of selecting another window if that exact destination is unavailable.
- The owner requested Vicinae to close on Escape and focus loss. The pinned settings keys are `escape_key_behavior = "close_window"` and `close_on_focus_loss = true`. Because the pinned Vicinae documentation says focus-loss closing is ineffective with exclusive layer-shell keyboard interactivity, `launcher_window.layer_shell.keyboard_interactivity = "on_demand"` is also set.
- This Vicinae launcher behavior does not resolve the separate credential-paste clipboard privacy gate. The native Bitwarden paste action remains explicit; no unsupported default-action preference or custom credential injection was introduced.

### Implementation checklist

| Step | Status | Evidence |
| --- | --- | --- |
| Pin upstream source and retain license | VERIFIED (source inspection) | Vendored revision 0bab93dfe231b79fb53ad913020de76e00473112; BSD-2-Clause license and provenance record. |
| Add fail-closed destination guard | IMPLEMENTED — UNVERIFIED | New FocusGuard captures pre-picker target by KWin internal ID; bounded five-second focus return; no fallback to another window; five unit tests included. |
| Package Python/GLib runtime | IMPLEMENTED — UNVERIFIED | Nix Python environment uses pinned Nixpkgs dbus-python and pygobject3; package build includes import, py_compile and unittest checks. Those package checks have not been executed here. |
| Add declarative desktop service | IMPLEMENTED — UNVERIFIED | Home Manager user unit scoped to shared desktop module, Wayland condition, Plasma ordering, graphical-session lifecycle and restart rate limit. |
| Configure Vicinae close behavior | IMPLEMENTED — UNVERIFIED | Escape closes launcher; focus loss closes launcher; layer-shell keyboard interactivity set to on_demand as required by pinned config documentation. |
| Certify native Bitwarden paste privacy | BLOCKED | Native Clipboard.paste path temporarily offers unmarked clipboard content; sensitive-copy patch does not cover it. Requires separate privacy-preserving fix/evidence. |
| Document feature and recovery | IMPLEMENTED — UNVERIFIED | README and docs/validation.md updated. |
| Static/build verification | FAILED | Push-triggered Native validation workflow #615 ran `bash scripts/check` in `Lint and build every host` and returned failure. The connector exposed job-level conclusion but not the detailed log; root cause remains undetermined. |
| Live acceptance | BLOCKED | No deployment authorization or live Kubuntu session test. |
| HPC exclusion | VERIFIED (composition inspection) | The desktop module is not imported by the separate bmrc-hpc composition. |

### Repository changes

- Added `home/desktop/kde-auto-paste/` with the pinned upstream helper, support assets, license, provenance note, fail-closed guard and unit tests.
- Added `home/desktop/klipper-auto-paste.nix` and imported it from `home/desktop/default.nix`.
- Updated `home/desktop/vicinae.nix` with the approved Escape and focus-loss settings and the required on-demand layer-shell mode.
- Updated README.md and docs/validation.md with operation, limitations, diagnostics and rollback.
- No flake input or lock-file change, Ansible change, HPC change, or live deployment was made.

### Verification record

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Upstream source/license inspection | Exact pinned revision and valid BSD-2-Clause retention | Verified from upstream repository files | PASS (source inspection) |
| Focus-guard unit tests | Original target retained; no target or different picker fails closed | Five tests passed in a temporary local validation copy; the package-build invocation itself remains unrun | PASS (isolated unit tests) |
| Focus-guard/test syntax | Guard and tests compile | `python3 -m py_compile` completed successfully for FocusGuard and its test module in the temporary validation copy | PASS |
| Exact packaged Python/GLib imports | dbus, GLibEventLoop, GLib and GLibUnix import in service interpreter | Package build check authored; no Nix build run | NOT RUN |
| Helper/support Python syntax | All packaged helper and support modules compile | Package build check authored; auto_paste.py and portal modules not compiled here | NOT RUN |
| Home Manager unit and host scope | Wayland-only desktop unit; no HPC service | Source composition reviewed; Nix evaluation not run | NOT RUN |
| Vicinae setting schema | Exact enum and boolean values accepted by pinned build | Names/options confirmed in pinned config docs; Nix evaluation and live behavior not run | NOT RUN |
| Credential paste privacy | No unmarked clipboard offer retained by history or logs | Source inspection shows temporary ordinary clipboard offer; unresolved | BLOCKED |
| nix fmt -- --ci | No formatting changes | Not run | NOT RUN |
| git diff --check | No whitespace errors | Not run | NOT RUN |
| `bash scripts/check` (GitHub Actions Native validation #615) | Static checks and all host activation builds pass with lock unchanged | Step `Lint and build every host` failed; underlying log was not retrievable through the connector | FAIL |
| Live Klipper/Emojier/Vicinae tests | Acceptance matrix passes on three hosts | No deployment performed | BLOCKED |

Executed local checks against a temporary validation copy of the authored guard and tests:

```sh
python3 -m unittest discover -s /tmp/desktop-auto-paste-check/home/desktop/kde-auto-paste/tests -v
python3 -m py_compile /tmp/desktop-auto-paste-check/home/desktop/kde-auto-paste/support/focus_guard.py /tmp/desktop-auto-paste-check/home/desktop/kde-auto-paste/tests/test_focus_guard.py
```

All five unit tests passed; the syntax check passed. These checks do not certify the Nix-packaged interpreter or a live Wayland session.

Run from repository root after fetching the branch:
```sh
nix fmt -- --ci
git diff --check
./scripts/check
```

The package build also runs the exact-interpreter import check, Python compilation and FocusGuard unit tests. Live tests must remain separate and require deployment authorization.

### Final outcome

FAILED VERIFICATION. The declarative KDE helper and requested Vicinae launcher behavior are implemented in source but remain unverified. The required `scripts/check` CI step failed and the detailed diagnostic was unavailable through the connector. Native credential-paste privacy is BLOCKED. Live acceptance has not been performed. No merge, pull request or deployment has occurred.

### Owner-approved follow-up — Krohnkite minimum-size rule (2026-12-22)

The owner requested the Krohnkite global Window Rule workaround and specified
that the forced minimum size must be `1 × 1` (not `0 × 0`). Added a final
declarative Plasma Window Rule in `home/desktop/default.nix`:

- Window class: Unimportant (the `window-class` matcher is omitted, allowing
  KWin's default `UnimportantMatch`).
- Window types: Normal Window.
- Property: Minimum Size.
- Mode: Force.
- Value: `1,1` pixels.

The rule uses the existing pinned plasma-manager `programs.plasma.window-rules`
interface. Its serializer accepts scalar string values for KWin properties;
KWin's pinned `rulesettings.kcfg` declares `minsize` as QSize and
`minsizerule` as an integer rule mode. The generated KConfig serialization
and actual tiling behavior still require Nix evaluation and live acceptance.

Files changed by this follow-up:
- `home/desktop/default.nix`: appended global normal-window forced minimum
  size `1,1`.
- `README.md`: documented declarative rule and equivalent manual UI steps.
- `docs/validation.md`: recorded upstream/pinned-source evidence and remaining
  validation.

Status: IMPLEMENTED — UNVERIFIED. The existing CI failure #615 is unresolved;
this follow-up has not been built or independently validated. No merge or
deployment was performed.
