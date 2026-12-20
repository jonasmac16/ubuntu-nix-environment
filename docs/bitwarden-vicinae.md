# Bitwarden, Vicinae and SSH agent

This integration is deployed through the shared Home Manager desktop composition
on workstation-orcrb, laptop-xps and laptop-xps-2in1. bmrc-hpc is intentionally
excluded. Kubuntu continues to own Plasma, KWin, Qt/KDE Frameworks, PAM, SDDM
and system services. No Nix-built KDE plugin or Plasma runtime is added.

## Bitwarden Desktop SSH agent

Bitwarden Desktop remains the SSH-agent provider. Its application preference
is user-managed and is not provisioned by Home Manager:

1. Open Bitwarden Desktop, unlock the vault and enable its SSH-agent feature
   in the application's SSH-agent/security settings.
2. Authorize the SSH keys that should be available to the agent. Do not weaken
   vault lock or authorization settings to make unattended SSH work.
3. Keep Bitwarden Desktop running when using the agent. The socket is created
   by the application; the configured path can exist in the session before
   the application creates the socket.

The managed session variable is:

```sh
SSH_AUTH_SOCK=/home/jonas/.bitwarden-ssh-agent.sock
```

Home Manager publishes it through XDG environment.d, the Plasma
plasma-workspace/env hook (including D-Bus/systemd user-environment import),
Home Manager login-shell session variables, and Vicinae's systemd service.
These mechanisms do not start Bitwarden from its own socket and do not stop,
replace or reconfigure Kubuntu's native SSH-agent/PAM integration. Changing
the variable requires a fresh Plasma login for all already-running apps.

After a fresh login, check without exposing private key material:

```sh
printf '%s\n' "$SSH_AUTH_SOCK"
test "$SSH_AUTH_SOCK" = /home/jonas/.bitwarden-ssh-agent.sock
ssh-add -L
```

Only public keys are returned by ssh-add -L; avoid pasting them into logs.
Review effective OpenSSH settings for each existing Ansible-restored alias:

```sh
ssh -G <existing-alias> |
  grep -E '^(identityagent|identityfile|identitiesonly|forwardagent) '
```

Use a disposable test host/key to verify signing, SSH authentication and
Git-over-SSH. Test Bitwarden unlocked, locked and logged-out states. The
Ansible Vault-restored ~/.ssh/id_ed25519, public key, host aliases,
IdentityFile directives and provisioning behavior are deliberately retained.
Bitwarden's agent does not provide ssh-add key management or per-request
identity selection; test aliases with multiple possible identities.

## rbw and the Vicinae Bitwarden extension

Vicinae starts as a Home Manager systemd user service in graphical-session.target.
The pinned official Bitwarden extension is installed under its generated Nix
package directory. For the current pinned package that directory ID is
vicinae-extension-bitwarden-0, so its command ID is
@bl4zee1g/vicinae-extension-bitwarden-0:browse-vault. The Meta+G command
derives the directory ID from the selected extension package name, rather than
guessing from its manifest display name. It invokes that command directly
through the configured Home Manager Vicinae executable. The KDE Meta+P display-switching shortcut is left at its Kubuntu default.
The extension supports vault search, username/password/TOTP copy, paste to
the frontmost app, vault unlock and sync.

Complete rbw account setup interactively. For an existing Bitwarden account:

```sh
rbw config set email <account-email>
rbw login
rbw sync
rbw unlocked
```

Unlock the vault when prompted, and ensure a suitable pinentry program is
available on the user PATH. The extension is configured with the absolute
Nix-profile path to the pinned rbw executable, so its availability does not
depend on a shell-only PATH inherited by Plasma. The pinned Nixpkgs provides
rbw 1.15.0, which supports the extension's list --raw, search --raw and
get --list-fields operations.

The rbw agent, account session, pinentry state and Bitwarden credentials are
user-managed runtime state. Never add a master password, session token,
client secret, vault export, item data or private key to this repository,
Nix evaluation, generated settings, the Nix store or CI.

To inspect or recover the launcher:

```sh
systemctl --user status vicinae.service
systemctl --user restart vicinae.service
```

Open Bitwarden Desktop separately when the SSH-agent socket is unavailable;
restarting Vicinae does not start or unlock Bitwarden.

## Themes and clipboard behavior

Vicinae writes four custom themes from the shared
home/desktop/catppuccin-palette.nix source: Latte, Frappé, Macchiato and Mocha.
The selected desktop flavour is used for both Vicinae light and dark theme
slots, Peach is the accent, and the repository's FiraCode Nerd Font Mono
setting is reused. Changing flavour requires Home Manager rebuild/activation
and a fresh launcher session.

The pinned official Bitwarden extension is patched at Nix build time. All
extension Copy actions (passwords, usernames, TOTP codes and item links) use
the Nix-provided wl-copy 2.3.0 executable with --sensitive. This creates a
single clipboard offer containing normal text plus the KDE MIME marker
x-kde-passwordManagerHint with value secret. It does not first create an
unmarked Vicinae clipboard offer, so Klipper cannot record an intermediate
unprotected copy. Credential values are written to wl-copy through stdin,
not passed in process arguments.

Vicinae's built-in clipboard provider is explicitly configured with
ignorePasswords=true. Its Wayland clipboard server recognizes the same KDE
password marker and excludes the selection from Vicinae's own clipboard
history. Existing Clipboard.paste actions remain unchanged, so paste-to-frontmost
application continues to work normally.

The helper executable is provided through the Vicinae systemd user service
environment as VICINAE_WL_COPY. If it is absent or fails, the extension
reports a copy error instead of falling back to an unmarked clipboard offer.
No clipboard monitor, auto-clear, history deletion, Klipper preference or
KWallet configuration is added. Ordinary text clipboard history remains
enabled and unchanged.

Test with harmless dummy vault entries on a live Kubuntu Wayland session:
copy a password, username and TOTP value; confirm each remains pasteable in
another application and does not appear in Klipper history or Vicinae history.
Then copy ordinary text and confirm it continues to appear in both histories.
rbw-to-Klipper protection is now an approved requirement under the latest
owner amendment, but live host verification remains outstanding.

Bitwarden Desktop's separate password-copy path is still tested independently
for the KDE x-kde-passwordManagerHint=secret marker. Do not assume its behavior
from the rbw extension test. Until that separate test is done,
Bitwarden Desktop-to-Klipper exclusion remains unverified.

## KWallet and rollback

No KWallet binary, backend, wallet file, PAM integration, unlock-on-login
behavior, service or preference is configured by this change. Before/after
live checks are still required: confirm the same wallet unlock behavior and
that an existing KWallet-using application can access the wallet.

If a Home Manager activation causes a user-session regression, use
home-manager generations and reactivate the previous generation. This
reverts managed environment, launcher, shortcut and themes, but does not
change Bitwarden Desktop's own application preference or remove rbw's
user-managed authentication state. Do not edit native Kubuntu/PAM files
or delete Ansible-restored SSH keys as a recovery measure.

## Vicinae graphics backend on Kubuntu

Vicinae is wrapped per application with `config.lib.nixGL.wrap` and the
repository's existing `targets.genericLinux.nixGL.defaultWrapper = "mesa"`
configuration. This lets Vicinae use Kubuntu's host Mesa/OpenGL driver stack
without injecting Nix Qt/KDE libraries or changing the Plasma session's
graphics environment. Other desktop applications are not changed by this
Vicinae-specific wrapper.

On laptop-xps, test hardware rendering after pulling the feature branch and
activating the `laptop-xps` Home Manager configuration. First stop any
existing Vicinae process and restart its user service:

```sh
systemctl --user stop vicinae.service
systemctl --user reset-failed 'app-vicinae@*' 2>/dev/null || true
systemctl --user start vicinae.service
systemctl --user status vicinae.service
```

Then open Vicinae with `Meta+G` or run `vicinae server --open`. Do not set
`QT_QUICK_BACKEND=software` for this test: success means the NixGL-wrapped
application can initialize its normal hardware-accelerated OpenGL backend.
Inspect the service journal if it still fails:

```sh
journalctl --user -u vicinae.service -b --no-pager
```

Live graphics validation is specific to the laptop-xps Kubuntu/Intel Mesa
stack and must be completed before treating this workaround as verified.

## rbw pinentry window stacking

rbw uses the system `pinentry` alternative. On the tested Kubuntu laptop-xps
setup, that alternative resolves to `/usr/bin/pinentry-qt`. The shared Plasma
configuration includes a narrowly matched KWin rule for windows whose class
contains `pinentry` (including `pinentry-qt`). It keeps that prompt above
other windows, allows it to accept focus, and disables focus-stealing
prevention for that explicitly user-requested credential dialog. It does not
change the system pinentry alternative or apply to other Qt dialogs.

After Home Manager activation, test by locking rbw and invoking the Bitwarden
extension unlock action while Vicinae is open. The Qt pinentry dialog should
appear above Vicinae and accept keyboard input immediately. If it still opens
behind the launcher, inspect the live window class using KWin's window-info
tool and adjust the class matcher to the observed Wayland app ID/WM_CLASS.
CI can verify the generated KWin rule but cannot verify live stacking/focus.
