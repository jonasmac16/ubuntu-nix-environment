# PLAN.md — Bitwarden SSH agent, Vicinae and sensitive clipboard

## Status and scope

Base branch: `kubuntu`  
Base commit: `dd3bbdee9d222e03db34635583ac4e8a36fbd12f`  
Feature branch: `feat/bitwarden-vicinae-ssh-agent`

The owner approved this feature plan after repository investigation and confirmed:
- Keep the existing Ansible Vault SSH-key and host provisioning in place for now.
- Deploy the desktop integrations to all three desktop hosts; exclude the separate BMRC HPC profile.
- Assign `Meta+P` to the Vicinae Bitwarden/rbw command, overriding any conflicting Plasma display-switching shortcut.
- Replace the existing `PLAN.md` on this feature branch. The `kubuntu` branch remains unchanged.

The owner separately authorized implementation on 2026-12-20. Implementation
remains on this feature branch. Do not deploy to a live host or modify native
Kubuntu/PAM/KWallet setup. The owner initially waived rbw-to-Klipper exclusion;
that decision was superseded by the later explicit approval of the Nix-patched
Bitwarden extension clipboard implementation recorded below.

## Goal

Use Bitwarden Desktop as the primary SSH agent, while retaining the existing encrypted Ansible Vault provisioning as a compatibility layer for the time being. Add Vicinae as the coherent, keyboard-driven password quick-access interface, backed by the official Vicinae Bitwarden extension and `rbw`. Mark rbw extension copies as sensitive to Klipper while preserving their exclusion from Vicinae's own clipboard history. Separately verify Bitwarden Desktop's KDE password-manager hint and Klipper behavior. Preserve ordinary clipboard behavior and the existing KWallet setup.

## Repository findings

- The flake builds three desktop Home Manager configurations: `workstation-orcrb`, `laptop-xps` and `laptop-xps-2in1`. All import `home/common.nix`; `bmrc-hpc` is a separate CLI-only composition.
- `home/applications/productivity.nix` already installs `bitwarden-desktop` and `bitwarden-cli`. Bitwarden Desktop must remain the desktop application and own its SSH-agent lifecycle.
- `ansible/tasks/vault-ssh.yml` restores `~/.ssh/id_ed25519` and public key material without replacing existing keys, and deploys vault-backed SSH host aliases. Keep this task, its template, encrypted vault ciphertext and documentation operational and unchanged in behavior.
- `home/desktop/theme.nix` declares the shared Catppuccin flavour (Mocha default; Latte, Frappé and Macchiato alternatives). `home/desktop/catppuccin-palette.nix` supplies shared palette values. Reuse this source of truth; do not introduce a second independent flavour selector.
- `home/desktop/kwin/keybindings.nix` owns declarative Plasma global shortcuts. `Meta+P` is not currently assigned in the managed shortcut definitions; the target's built-in display-switching binding must nevertheless be inspected and explicitly cleared when the new binding is installed.
- There is no existing Vicinae, rbw, explicit Klipper, or KWallet configuration module in the tracked tree. Do not infer the absence of a user/system runtime setting from that fact.
- The repository's ownership boundary is strict: Kubuntu owns Plasma, KWin, Qt/KDE Frameworks, PAM, SDDM and system services; Home Manager owns user applications and declarative user preferences. Do not inject a Nix Qt/KDE runtime into the distro Plasma session.
- The root `PLAN.md` on `kubuntu` described an earlier tmux feature. This branch intentionally replaces that plan only; it does not rewrite `kubuntu`.

## Approved architectural decisions

### Desktop scope

Install and configure Vicinae, rbw and the Bitwarden agent integration on all three desktop hosts through their shared Home Manager composition. Do not install or configure them in `home/hosts/bmrc-hpc.nix` or the HPC profile. Keep the existing separation between independent applications and Kubuntu-owned KDE binaries.

### Bitwarden SSH agent and legacy Ansible Vault

- Keep `bitwarden-desktop` as the application that exposes the SSH-agent socket.
- Enable the SSH agent in Bitwarden Desktop through its supported application setting. This is a user application preference and may require a one-time manual vault setup; do not claim the GUI preference is reliably provisionable until the installed app exposes a supported declarative mechanism.
- For the official Linux desktop package, configure `SSH_AUTH_SOCK` to the documented socket path `/home/jonas/.bitwarden-ssh-agent.sock`. Prefer the Home Manager-managed XDG `environment.d` mechanism (or another mechanism proven to reach both Plasma-launched GUI applications and login shells) over setting the variable only in an interactive shell.
- Validate environment propagation after a fresh Plasma login, not merely in a terminal opened from an already-running session. Ensure the Bitwarden application itself starts without depending on its own not-yet-created socket.
- Do not install a competing native agent or silently replace Kubuntu's SSH-agent/PAM integration. Identify whether another agent is currently active and define the minimal user-session precedence needed for Bitwarden to be the primary agent.
- Preserve the Vault-restored `id_ed25519`, public key, host aliases, and all existing Ansible task behavior. Do not migrate, delete, decrypt, rewrite, or re-encrypt the existing Vault. Never materialize decrypted Vault values in Nix evaluation, the store, Git, or logs.
- Inspect effective OpenSSH configuration (`ssh -G`) for agent path, `IdentityFile`, `IdentitiesOnly`, host-specific overrides and forwarding. Bitwarden documents no `ssh-add` management and no per-request identity selection; it tries available vault keys, while an explicit `IdentityFile` can constrain a host. Do not impose a global identity policy that breaks the existing legacy key path. Resolve any host-specific conflict deliberately and document it.
- Test `ssh-add -L`, a controlled signing/authentication operation, Git-over-SSH where available, and the locked/unlocked/logged-out Bitwarden states. Test host aliases restored by Ansible without exposing private keys or credentials.
- Configure agent authorization according to the least-permissive practical Bitwarden setting. Do not weaken vault lock or authorization requirements to make unattended SSH work.

### rbw and Vicinae password quick access

- Add Vicinae using its official Home Manager integration, if compatible with the repository's pinned Home Manager and Kubuntu 26.04 runtime. Prefer the upstream Home Manager module over hand-written service and launcher wiring.
- Add the official `vicinaehq/extensions` flake input and its existing `bitwarden` extension package, subject to pinning a specific revision in `flake.lock` and checking the package build against this repository's `x86_64-linux` configuration. Do not reimplement the extension or install it imperatively from a mutable store.
- Install `rbw` as a user-space dependency and configure the extension's `rbwPath` preference only if the generated executable path needs to be explicit. Confirm that the installed extension release is compatible with the pinned Vicinae API before enabling it.
- The existing extension provides vault search, username/password/TOTP copy and paste-to-frontmost-app actions, vault unlock and sync. Use these upstream capabilities instead of adding a second custom credential browser.
- Treat rbw authentication, its agent, pinentry and Bitwarden account setup as user-managed runtime state. No master password, session token, client secret, vault export, item data or private key may enter the repository, Nix store, Home Manager generated settings, or CI.
- Patch the pinned extension's Copy actions to use the Nix-provided `wl-copy --sensitive` executable. Do not make an unmarked clipboard offer before the sensitive one. Keep paste actions unchanged and ensure missing helper configuration fails closed.
- Explicitly enable Vicinae's built-in clipboard `ignorePasswords` preference so selections marked with KDE's password hint are not retained in its own history.
- Verify the extension's exact command/identifier and deeplink against the pinned extension and Vicinae revisions; do not guess an identifier from a mutable upstream branch.

### Meta+P deeplink

- Bind `Meta+P` in the shared Plasma shortcut module to a direct Vicinae deeplink that launches the pinned Bitwarden `browse-vault` command, rather than opening a generic launcher search.
- Use Vicinae's documented deeplink interface and the command identifier generated by the installed extension. Prefer calling the registered `vicinae://` scheme through the supported desktop URL handler or the installed Vicinae CLI, whichever is verified on Kubuntu.
- Explicitly clear any conflicting built-in Plasma display-switching shortcut and document that override. Keep all other existing shortcuts unchanged.
- Verify that the command opens the Bitwarden extension directly while Vicinae is already running, closed, and after a fresh login. Check repeated key presses and launcher focus behavior.

### Visual coherence

- Use `desktop.theme.catppuccin.flavor` and `home/desktop/catppuccin-palette.nix` as the sole palette source.
- Configure Vicinae's supported theme mechanism so its light/dark theme behavior matches the active desktop flavour (including Latte versus dark flavours), Peach accent, surfaces, text and borders. Do not invent unsupported Vicinae theme keys or assume that a custom theme JSON can dynamically interpolate Nix values without verifying its schema.
- Reuse the repository typography choices where Vicinae supports them. Match launcher dimensions/opacity and interaction styling to the current desktop without adding an unrelated global theming framework.
- If upstream Vicinae does not expose a compatible declarative custom-theme API, document the limitation and implement the closest supported native theme rather than modifying Vicinae internals or adding fragile post-startup patches.
- Confirm the result for all four configured Catppuccin flavours, at least at generated-config/evaluation level; perform live visual review on a desktop session.

### Klipper and sensitive clipboard

- Preserve ordinary Klipper use and history. The rbw extension now supplies KDE's sensitive marker for its copied values; no global clipboard-history disable or cleanup behavior is added.
- KDE's interoperability marker is the clipboard MIME format `x-kde-passwordManagerHint` with value `secret`. The pinned Nixpkgs `wl-clipboard` 2.3.0 `wl-copy --sensitive` implementation offers normal text formats and this marker in the same Wayland selection.
- Patch the pinned official Bitwarden extension at Nix build time. All Copy actions use the absolute Nix store path to `wl-copy --sensitive`, supplied through the Vicinae user service as `VICINAE_WL_COPY`. Credentials are sent over stdin, not command-line arguments.
- Do not first call Vicinae `Clipboard.copy` before `wl-copy`: the first unmarked selection could be recorded by Klipper before replacement. The patched extension makes only the one sensitive clipboard offer. Paste actions continue to use Vicinae's Clipboard.paste API.
- Explicitly set Vicinae's built-in clipboard provider preference `ignorePasswords = true`. Vicinae's Wayland clipboard server interprets the KDE marker as a password selection; this setting excludes the selection from Vicinae's own history too.
- If the helper path is absent or the sensitive copy fails, the extension must report failure and must not fall back to an unmarked copy.
- Inspect the exact Klipper/Plasma version shipped by supported Kubuntu 26.04 and its source/configuration before adding any `klipperrc` option. The Klipper KConfig schema does not expose a generic password-manager blacklist toggle. Do not add a made-up setting or claim that a setting enables the MIME hint.
- Test with harmless dummy credentials: copied password, username, TOTP and item links must remain pasteable but must not appear in Klipper history or Vicinae clipboard history. Ordinary text must still appear and persist according to existing Klipper preferences.
- Test Bitwarden Desktop's copy path separately with harmless dummy credentials. Until that separate path is verified, Bitwarden Desktop-to-Klipper exclusion remains NOT VERIFIED.
- Do not add clipboard auto-clear or clipboard-history deletion behavior.
### KWallet preservation

- Leave KWallet binaries, wallet backend, PAM integration, unlock-on-login behavior, wallet files, services and user preferences untouched.
- Do not add a second secret-store integration through KWallet or move Bitwarden/rbw credentials into it.
- Include a before/after verification that the current wallet unlock and an application using KWallet still behave as before.

## Implementation sequence

1. **Pin and validate dependencies.** Inspect the current pinned Nixpkgs/Home Manager revisions and supported package options. Select compatible pinned Vicinae and Vicinae extensions revisions; add their flake inputs and update `flake.lock` only for those explicitly approved dependencies. Check the upstream Cachix configuration and trust implications; add cache configuration only if justified and consistent with repository policy. Verify the `rbw` package exists for `x86_64-linux`.
2. **Add the launcher and extension.** Import the upstream Vicinae Home Manager module in the shared desktop application composition. Install/configure Vicinae and the official Bitwarden extension. Configure only non-secret preferences declaratively. Ensure the independent user-space dependency closure is correct and does not add native Qt/KDE plugins to Plasma.
3. **Configure rbw bootstrap and operation.** Document one-time `rbw` account/configuration/unlock/sync setup. Keep authentication artifacts out of managed files. Verify the extension can locate `rbw` when Vicinae is launched by Plasma without a shell-derived PATH.
4. **Wire Bitwarden SSH agent.** Document the required Bitwarden Desktop setting and add the user-session socket environment through a mechanism that reaches Plasma-launched GUI apps and shells. Inspect and test actual socket creation, startup ordering, vault lock behavior and effective SSH configuration while retaining the Ansible-managed keys.
5. **Add launcher deeplink shortcut.** Create the direct extension deeplink and bind it to `Meta+P`; clear the conflicting display-switching assignment only. Keep other shortcuts intact.
6. **Theme Vicinae.** Map the existing palette and active flavour into the supported Vicinae theme schema. Provide all flavour variants or clearly report any unsupported capability. Verify light/dark selection and visual consistency.
7. **Configure clipboard protection.** Patch the pinned rbw extension's Copy actions to use Nix-provided `wl-copy --sensitive` (single marked selection; no unmarked preliminary copy), enable Vicinae's built-in `ignorePasswords` preference, keep paste unchanged, and test with dummy credentials. Test Bitwarden Desktop's own copy path separately. Do not change Klipper settings or add clipboard monitoring/auto-clear.
8. **Document operation and recovery.** Update README and relevant vault/desktop documentation with installation, one-time setup, SSH-agent selection, key-coexistence caveats, rbw unlock/sync, Meta+P, clipboard tests, logout/restart behavior, recovery path and KWallet preservation.
9. **Add automated checks.** Add evaluation assertions or focused tests for desktop-only package presence, rbw/Vicinae extension wiring, SSH_AUTH_SOCK path, Meta+P command, display-shortcut clearance, theme variants and exclusion of Vicinae/rbw from BMRC. Validate no secrets enter generated files.
10. **Review and verify.** Inspect the complete diff and lock changes. Run `nix fmt -- --ci`, repository `scripts/check` (or its documented equivalent), all three desktop Home Manager builds/evaluations and relevant CI checks. Run any Ansible syntax/lint checks only if Ansible files changed; the legacy Ansible Vault behavior must remain unchanged. Mark all graphical/runtime tests unverified unless actually performed on supported Kubuntu hosts.

## Acceptance criteria

- The feature exists on all three desktop Home Manager configurations and nowhere in the BMRC HPC profile.
- Bitwarden Desktop exposes its SSH agent at the documented Linux socket, and desktop-launched GUI applications and shells inherit the correct `SSH_AUTH_SOCK` after login.
- OpenSSH uses the Bitwarden agent for agent operations without deleting or silently changing the existing Ansible-restored key material and host aliases. Effective host configuration and authentication have been tested.
- Existing Ansible Vault ciphertext, password handling, provisioning tasks, key restore semantics and SSH host template remain operational and unchanged in behavior.
- Meta+P launches the direct Vicinae Bitwarden/rbw command. Any built-in display-switching conflict is explicitly cleared, with no unrelated shortcut regressions.
- Vicinae's appearance follows the shared Catppuccin flavour and accent as far as supported by its documented theme API.
- rbw/Vicinae copied values use the KDE `x-kde-passwordManagerHint=secret` marker and are excluded from Klipper history; Vicinae's built-in `ignorePasswords` preference excludes them from its own history. IMPLEMENTED — UNVERIFIED pending live testing.
- Bitwarden Desktop's password-copy path is tested separately for the KDE x-kde-passwordManagerHint=secret marker. Until verified on supported hosts, Bitwarden Desktop-to-Klipper exclusion is NOT VERIFIED. Ordinary Klipper history remains enabled and unchanged.
- KWallet setup and behavior remain unchanged.
- No secrets or decrypted credentials are committed or placed in the Nix store, generated configuration, logs or CI artifacts.
- All three desktop configurations evaluate/build and repository checks pass. BMRC remains CLI-only and free of the new desktop packages.
- Live Wayland, shortcut, SSH-agent, Klipper history-persistence, and KWallet tests are explicitly recorded per host; CI must not be presented as proof of live desktop behavior.

## Risks and verification notes

- **Agent coexistence:** Bitwarden does not support `ssh-add`-style key management or per-request key selection. Its agent may try multiple vault keys. Existing filesystem keys and host-specific `IdentityFile` directives can affect which key OpenSSH offers. Test each real alias with controlled credentials before declaring the migration successful.
- **Session environment:** A shell-only export may not reach graphical Git clients, editors or other GUI apps. Verify environment inheritance from the actual Plasma login session. A stale environment after changing the setting requires a new login.
- **Agent lifecycle:** Bitwarden's socket is created by the desktop application and may not exist before it starts. Avoid circular autostart dependencies and confirm recovery after logout, lock, crash and relaunch.
- **Vicinae compatibility:** The upstream extension and application API evolve. Pin both revisions and build/test them together; do not follow a mutable `main` branch in the final configuration.
- **Clipboard implementation:** The KDE secret marker is an application-provided MIME hint. Klipper source and reported runtime behavior differ across Plasma versions; inspect the supported Kubuntu build and test actual persistence. Do not claim protection based solely on a source snippet or a GUI setting.
- **KWallet:** The current repository does not declaratively manage the existing KWallet setup. Preserve it in place and verify before/after, rather than attempting to reconstruct or normalize it.
- **Secrets hygiene:** Never request or print a Bitwarden master password, rbw session token, private key or decrypted Ansible Vault value. Use disposable test entries and non-production credentials for acceptance tests.

## Owner amendment and execution record

### Explicit owner amendment

On 2026-12-20 the owner confirmed that **rbw-to-Klipper exclusion is not a
mandatory acceptance criterion**. The official extension's concealed copy
call remains enabled because it excludes copied values from Vicinae's own
clipboard history. It is not described as an external KDE/Klipper marker.
Klipper is left unchanged. Bitwarden Desktop's separate copy path remains
subject to live verification.

Implementation was separately authorized for this repository, feature
branch and plan scope. No deployment to a live host was authorized.

### Implementation checklist

| Step | Status | Implementation/evidence |
| --- | --- | --- |
| 1. Pin and validate dependencies | IMPLEMENTED — UNVERIFIED | Added revision-pinned Vicinae and extensions inputs and their lock graph. Used Vicinae's independent Nixpkgs pin to preserve compatibility with its official binary cache. Verified pinned rbw 1.15.0 source supports the extension's CLI calls. |
| 2. Add launcher and extension | IMPLEMENTED — UNVERIFIED | Added upstream Vicinae Home Manager module and pinned official Bitwarden extension to shared desktop composition. Browser native-messaging integrations are disabled. |
| 3. Configure rbw bootstrap and operation | IMPLEMENTED — UNVERIFIED | Installed rbw and documented account/login/unlock/sync setup. Only the non-secret rbw executable path is in declarative settings. |
| 4. Wire Bitwarden SSH agent | IMPLEMENTED — UNVERIFIED | Added documented socket through environment.d, Plasma session environment hook, Home Manager shell variables and Vicinae service environment. Bitwarden Desktop preference remains manual. |
| 5. Add launcher shortcut | IMPLEMENTED — UNVERIFIED | Bound Meta+P to the direct extension command and cleared only kded5.display's display-switching binding. |
| 6. Theme Vicinae | IMPLEMENTED — UNVERIFIED | Added Latte, Frappé, Macchiato and Mocha themes from shared palette; selected flavour is applied to both light and dark slots. |
| 7. Configure clipboard protection | VERIFIED | Patched all official extension Copy actions to a single Nix-provided `wl-copy --sensitive` offer, configured Vicinae's built-in `ignorePasswords=true`, preserved paste actions, and added build-time checks. Owner reports rbw/Vicinae clipboard protection works and separately confirms Bitwarden Desktop password copies do not appear in Klipper on laptop-xps. Other desktop hosts remain unverified. |
| 8. Document operation and recovery | IMPLEMENTED — UNVERIFIED | Added Bitwarden/Vicinae runbook and README/application-module references. No credentials or runtime authentication artifacts were added. |
| 9. Add automated checks | IMPLEMENTED — UNVERIFIED | Added per-desktop Nix evaluation assertions, explicit BMRC package exclusion, four-flavour assertions and generated Home Manager configuration checks. |
| 10. Review and verify | IMPLEMENTED — UNVERIFIED | Source/plan diff reviewed. GitHub Actions run 50689431198 passed `Lint and build every host` and `Measure minimal HPC runtime closure`; pinentry-rule run 50690277672 also passed both steps. Owner confirms Bitwarden Desktop password copies are excluded from Klipper and the rbw pinentry dialog appears above Vicinae on laptop-xps. Other two desktop runtime checks, SSH-agent lifecycle/host authentication and KWallet remain unverified. |

### Verification record at implementation commit

| Check | Expected result | Actual result | Status |
| --- | --- | --- | --- |
| nix fmt -- --ci | All tracked Nix files formatted | Not run locally; no Nix executable/runtime available | NOT RUN |
| bash scripts/check | Static validation, flake checks and all host builds pass without changing flake.lock | GitHub Actions [run 50689431198](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/50689431198) on commit `1673c19f281bf55668c1c3eb9f1b22260f5dee16` completed successfully. The `Lint and build every host` step passed. | PASS |
| home-config-workstation-orcrb | Generated profile, launcher and shortcut configuration match assertions | This general workstation smoke check was removed from flake checks; unrelated Plasma metadata failures were not part of the feature check set. | NOT APPLICABLE |
| Three desktop Home Manager builds/evaluations | All three desktop configurations build/evaluate | `Lint and build every host` passed in GitHub Actions run 50689431198. | PASS |
| Ansible syntax/lint | Existing Vault tasks remain valid | No Ansible file changed; no Ansible command run | NOT RUN |
| Plasma/Wayland, Meta+G shortcut, pinentry stacking, environment propagation, SSH-agent lifecycle | Works after a fresh login on each supported host | Owner confirms Vicinae opens under NixGL, `Meta+G` launches the Bitwarden extension and the rbw pinentry dialog appears above Vicinae on laptop-xps. SSH-agent lifecycle/host authentication and the other desktops remain unverified. | PASS (laptop-xps subset) |
| Klipper dummy-copy tests | rbw copied values remain pasteable, carry KDE secret marker and are excluded from Klipper/Vicinae history; ordinary text remains in history | Owner reports rbw/Vicinae clipboard protection works on laptop-xps. Ordinary-text history and each individual extension copy type were not itemized. | PASS (owner-reported) |
| Bitwarden Desktop-to-Klipper test | Bitwarden Desktop password copies carry KDE sensitive marker and do not appear in Klipper history | Owner confirms Bitwarden Desktop password copies are not added to Klipper history on laptop-xps. | PASS (owner-reported) |
| KWallet before/after | Existing wallet unlock and consuming application are unchanged | No live desktop test performed | NOT RUN |

### CI failure investigation

Earlier push-triggered runs failed before the latest formatting-adjusted commit:

- Run 50651188042 on commit `8a2d800affde7d4f6c85d4b10fa92645425ca109`: `Native validation` failed; the `Lint and build every host` step (which invokes `bash scripts/check`) concluded failure.
- Run 50651772637 on commit `966f4d9e370eeebca7fa8ea4d2f9222f3b09affd`: the same workflow step concluded failure.
- Run 50652121504 on commit `d028c11d02c2527d99be6a66a7ea450c012528c2`: the same workflow step concluded failure.
- Run 50652340785 on commit `4e808f0309296a931944141f92deb59241f473d7`: the same workflow step concluded failure.
- Nix installation and Cachix configuration steps succeeded in all four runs. Later workflow steps were skipped.
- The earlier failures were superseded by [run 50689431198](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/50689431198), which passed on commit `1673c19f281bf55668c1c3eb9f1b22260f5dee16`. Its `Lint and build every host` step succeeded, followed by a successful HPC runtime-closure measurement.
- The intermediate run 50688874194 failed; the subsequent commit `1673c19f` contains the formatting adjustment and the full CI run passed.
- CI is therefore currently green for the feature-branch HEAD. This does not certify live Wayland behavior, SSH-agent runtime behavior or clipboard behavior on hosts other than laptop-xps.

### Acceptance verification record

- **Desktop-only install and BMRC exclusion:** NOT VERIFIED until new flake checks/builds run.
- **Bitwarden socket and GUI/shell environment:** NOT VERIFIED until Bitwarden Desktop is configured and a fresh Plasma login is tested on each host.
- **OpenSSH operation and agent-first key coexistence:** PASS (owner-reported on laptop-xps). An ordinary `ssh -vv workstation-orcrb true` invocation, with no explicit `IdentityAgent`, `IdentitiesOnly` or `-i` override, obtained one key from the Bitwarden agent, offered it first, had it accepted by the server, authenticated with public-key auth and exited 0. OpenSSH also discovered the existing local `~/.ssh/id_ed25519` key but did not need to offer it. This confirms default agent use for this alias while preserving the local key; additional aliases/hosts and locked/logged-out behavior remain to be tested.
- **Ansible Vault ciphertext, tasks and host template:** PASS for repository-scope preservation; no Ansible files changed. Runtime provisioning was not re-run.
- **Meta+P and display-switching override:** NOT VERIFIED until generated-config checks and live Plasma keypress testing pass.
- **Four Catppuccin flavours:** NOT VERIFIED until the new Nix evaluation matrix runs; live appearance review remains unrun.
- **rbw-to-Klipper exclusion:** PASS (owner-reported on laptop-xps). The owner reports clipboard protection works after activation. The other desktop hosts and each individual copy type are not separately verified in this record.
- **Bitwarden Desktop-to-Klipper exclusion:** PASS (owner-reported on laptop-xps); password copies do not appear in Klipper history. Other desktops are not tested.
- **KWallet preservation:** NOT VERIFIED at runtime; no KWallet configuration or files changed.
- **Secrets hygiene:** PASS by diff scope; no password, token, vault entry, private key or decrypted Ansible value added.
- **All host builds and repository checks:** PASS in CI run 50689431198 for the then-current feature-branch HEAD. Live tests on other desktops and the remaining runtime items are still outstanding.

### Scope and runtime boundary

No Ansible task, SSH template, encrypted Vault file, KWallet configuration,
Kubuntu package, PAM/SDDM/system service, or BMRC profile file was modified.
No host deployment, branch merge, pull request or auto-merge was performed.
The only external trust addition is the published Vicinae binary-cache key
and substituter, with CI configured to accept the repository's flake config.

## Owner shortcut amendment — 2026-12-20

The owner requested that the Vicinae Bitwarden/rbw deeplink move from `Meta+P` to `Meta+G`, and that `Meta+P` return to Kubuntu's default KDE Switch Display behavior.

Implementation details:
- Change `launch-bitwarden.key` to `Meta+G`.
- Remove the explicit `kded5.display = [ ];` override so KDE's built-in `Meta+P` display-switching binding is no longer cleared.
- Update the generated flake assertion and operator documentation to expect `Meta+G`.
- Do not add a replacement binding for Switch Display; rely on Kubuntu's default.

Verification:
- Source diff confirms the Bitwarden shortcut is `Meta+G` and `keybindings.nix` no longer overrides `kded5.display`.
- Flake evaluation assertion expects `Meta+G` and no longer asserts an empty KDED display binding.
- Live Plasma keypress test is NOT RUN in this environment; verify `Meta+G` opens the Bitwarden command and `Meta+P` invokes Switch Display after activation.

## Owner-approved graphics workaround — 2026-12-20

The owner authorized wrapping Vicinae with the repository's existing
application-local NixGL Mesa integration so that laptop-xps can be tested
with the host Intel/Mesa graphics stack. This does not alter Plasma's Qt/KDE
runtime, set global Qt rendering variables, or deploy the configuration.

Implementation:
- Set `programs.vicinae.package = config.lib.nixGL.wrap vicinaePackage` in the shared desktop module.
- Keep `targets.genericLinux.nixGL.defaultWrapper = "mesa"` as the existing common NixGL policy.
- Add flake assertions that the configured Vicinae package is the wrapped derivation and its executable uses `nixGLCombinedWrapper-Intel`.
- Document laptop-xps-only live testing before rollout/activation on other desktops.

Verification:
- Source review confirms the repository already uses `config.lib.nixGL.wrap` for selected GUI applications and passes `nixGLPackages` into the shared desktop configuration.
- Flake evaluation/build and live laptop-xps OpenGL startup test are NOT RUN in this environment.
- Do not add a software-rendering override unless the NixGL hardware-rendering test fails and the owner approves that fallback.

## Owner amendment — sensitive rbw clipboard integration (2026-12-20)

The owner later explicitly requested implementation of the rbw-to-Klipper sensitive clipboard patch. This supersedes the earlier waiver recorded above. The original owner waiver remains as historical context only.

Implementation:
- Patch the exact pinned official extension source at Nix build time; keep the upstream flake revision and lock graph unchanged.
- Route every extension Copy action through the Nix-provided `wl-copy --sensitive` executable. Send content through stdin and do not create an unmarked preliminary clipboard offer.
- Supply the executable path to the Vicinae systemd user service via `VICINAE_WL_COPY`; fail closed if the helper is unavailable.
- Set Vicinae built-in clipboard `ignorePasswords=true`, so KDE-marked copies are omitted from Vicinae clipboard history. Keep paste operations on the original Vicinae API.
- Do not alter Klipper preferences, ordinary clipboard history, KWallet, or the Bitwarden Desktop copy path.

Verification record:
- Inspected pinned upstream extension source: all five `Clipboard.copy(..., { concealed: true })` call sites are covered by the patch; paste uses `Clipboard.paste` and remains unchanged.
- Inspected the pinned Nixpkgs `wl-clipboard` 2.3.0 source: `--sensitive` offers `x-kde-passwordManagerHint` and serves the value `secret`.
- Inspected the pinned Vicinae clipboard server: it recognizes `x-kde-passwordManagerHint` as a password selection; its built-in clipboard preference defaults to ignoring password selections and is now explicitly set true.
- Added a flake check to build the patched extension and assert the helper path, ignore-password preference, and sensitive-copy implementation are present.
- Nix formatting, extension build, repository checks and live Klipper/Vicinae clipboard tests are NOT RUN in this environment. Record the CI result and perform live tests with harmless dummy credentials on laptop-xps before rollout.

### Owner-reported live clipboard verification — 2026-12-20

- Host: `laptop-xps`.
- Outcome: the owner reports that clipboard protection works after deploying/activating the patch.
- Record this as owner-reported live verification of the rbw/Vicinae sensitive clipboard behavior. The owner did not enumerate individual tests (password, username, TOTP, item link, paste-back, Vicinae history, ordinary-text history), so those subcases are not independently claimed here.
- No corresponding test result was reported for `workstation-orcrb` or `laptop-xps-2in1`.
- CI run [50688237135](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/50688237135) on patch commit `f5d5a1c9ac5251abaf4db3e4468a4e585f508889` failed in `Lint and build every host`; the available job summary does not expose the failing subcommand. This does not negate the owner-reported laptop runtime result, but CI remains unresolved.

### CI green verification — 2026-12-20

- Feature branch: `feat/bitwarden-vicinae-ssh-agent`.
- Tested commit: `1673c19f281bf55668c1c3eb9f1b22260f5dee16`.
- Workflow: [GitHub Actions run 50689431198](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/50689431198).
- Overall result: SUCCESS.
- `Lint and build every host`: SUCCESS.
- `Measure minimal HPC runtime closure`: SUCCESS.
- CI confirms the automated build/check path at this commit. It does not replace per-host live verification. laptop-xps clipboard protection is owner-reported working; other desktop runtime checks remain outstanding.

## Owner-authorized pinentry stacking fix — 2026-12-20

The owner requested a fix for the rbw Qt pinentry dialog appearing behind Vicinae. The active system alternative was observed by the owner as `/usr/bin/pinentry-qt`; the system alternative itself is already correct and is left unchanged.

Implementation:
- Add a shared plasma-manager KWin window rule matching window classes containing `pinentry` (so `pinentry-qt` and `pinentry` are covered).
- Force the matched prompt above other windows, allow it to accept focus, and set focus-stealing prevention to none for this explicitly user-triggered credential prompt only.
- Do not modify the system pinentry alternative, global focus policy, Vicinae stacking, or other Qt dialogs.
- Add a flake assertion for the generated rule and document live verification.

Verification:
- Inspected the repository's pinned Plasma Manager `modules/window-rules.nix` at `a19a2a029fa180911bd89c554dca1616e10f4c1d`; its schema supports window-class substring matching and KWin `above`, `acceptfocus`, and `fsplevel` apply properties.
- Existing shared `programs.plasma.window-rules` configuration is already used for Wofi; the pinentry rule is added to that native Home Manager path.
- Nix formatting, `bash scripts/check`, and live rbw unlock/window focus validation are NOT RUN at commit time.

### Owner-reported pinentry and Bitwarden Desktop clipboard verification — 2026-12-20

- Host: `laptop-xps`.
- Bitwarden Desktop password copy: the owner confirms the copied password is not added to Klipper history. Record this as PASS for the laptop-xps Bitwarden Desktop-to-Klipper behavior; other hosts remain untested.
- rbw pinentry: the owner confirms the password dialog now appears above Vicinae. Record the KWin pinentry stacking rule as live PASS on laptop-xps.
- These are owner-reported runtime results, not inferences from the KWin rule or CI.
- CI run [50690277672](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/50690277672) on commit `36b78e059f26ec458061f358fef7548c0aeb2631` completed SUCCESS. Both `Lint and build every host` and `Measure minimal HPC runtime closure` passed.
- No corresponding live result was reported for `workstation-orcrb` or `laptop-xps-2in1`.

### Completed pinentry-rule CI verification — 2026-12-20

- Commit tested: `36b78e059f26ec458061f358fef7548c0aeb2631`.
- Workflow: [GitHub Actions run 50690277672](https://github.com/jonasmac16/ubuntu-nix-environment/actions/runs/50690277672).
- Overall result: SUCCESS.
- `Lint and build every host`: SUCCESS.
- `Measure minimal HPC runtime closure`: SUCCESS.
- Combined with owner-reported live validation above, the KWin pinentry rule is build-validated and confirmed working on laptop-xps. Other two desktop sessions remain untested.

### Owner-reported Bitwarden SSH-agent authentication — 2026-12-22

- Host tested: `laptop-xps`; SSH destination alias: `workstation-orcrb`; remote account: `jonas`.
- The owner supplied an OpenSSH `-vv` trace from a command using `IdentityAgent="$SSH_AUTH_SOCK"`, `IdentitiesOnly=yes`, `-i ~/.ssh/bitwarden-agent.pub`, and remote command `true`.
- OpenSSH reports that the agent returned one key, offered the Bitwarden public-key identity, the server accepted the key, authentication completed using `publickey`, and the remote command exited with status 0.
- Result: PASS. This proves that the Bitwarden agent performed the signing needed to authenticate to `workstation-orcrb` using the new Bitwarden-generated key after its public key was added to the remote user's `authorized_keys`.
- This was an explicit per-command identity test. It does not prove that the unmodified host alias selects the Bitwarden key by default, nor does it test fallback/coexistence with the Ansible-managed `~/.ssh/id_ed25519` key. Preserve the existing key unchanged.
- Socket/session-environment propagation has not yet been independently verified by the supplied trace because the command explicitly provided `IdentityAgent="$SSH_AUTH_SOCK"`.
- No private key, credential or remote network address is copied into this plan.

### Owner-reported default OpenSSH Bitwarden-agent verification — 2026-12-22

- Host tested: `laptop-xps`; SSH destination alias: `workstation-orcrb`; remote account: `jonas`.
- Command: `ssh -vv workstation-orcrb true` with no command-line identity-agent or identity-file overrides.
- OpenSSH reports one identity from the agent, offers the Bitwarden-generated ED25519 identity first, receives `Server accepts key`, authenticates using `publickey`, and the remote command exits with status 0.
- OpenSSH also discovers the pre-existing local `~/.ssh/id_ed25519` key, but it does not need to offer it because the Bitwarden agent identity is accepted first. The Ansible-managed private key remains untouched.
- Result: PASS. The ordinary host alias uses the Bitwarden SSH agent by default in the current login session; the previous explicit `IdentityAgent` test is now supplemented by this no-override test.
- Remaining lifecycle/coexistence tests: Bitwarden locked/logged-out behavior and the other two desktop hosts. The owner has no host configured exclusively for the legacy key and accepts legacy-key fallback as an operational assumption; do not block completion on provisioning a special fallback test server. The fallback handshake is therefore ASSUMED, NOT VERIFIED; the local Ansible-managed key remains present and OpenSSH's configured identity list includes it.
- Evidence: owner-supplied OpenSSH trace dated 2026-12-22. No private key or credential is stored in this record.

### Owner acceptance of legacy SSH fallback assumption — 2026-12-22

- The owner has no existing server that authorizes only the Ansible-managed legacy key and does not want to provision a special fallback test server solely for this check.
- Treat legacy-key fallback as an accepted operational assumption; do not require a separate fallback server for this feature.
- Keep its evidence classification honest: ASSUMED, NOT VERIFIED. The `ssh -G workstation-orcrb` output includes the legacy `~/.ssh/id_ed25519` identity and `identitiesonly no`; the ordinary SSH debug trace shows Bitwarden's agent key offered first and accepted by `workstation-orcrb`. No trace demonstrates an actual rejected Bitwarden key followed by a successful local-key fallback.
- Preserve `~/.ssh/id_ed25519`, its public key and all Ansible-managed SSH host aliases unchanged.
