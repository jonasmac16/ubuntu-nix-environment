# PLAN.md — Set the SSH terminal type for BMRC hosts

## 1. Scope and execution gate

Feature plan for branch `feat/bmrc-ssh-term-xterm`, based on `kubuntu` at commit `1334233d333f7b231142b623369997dbd63251d8` (10 December 2026).

Planning only. Do not implement, deploy, decrypt production Vault data, or open a pull request until separately authorised.

- Set the remote session terminal type to `xterm` for every SSH alias whose alias name contains the literal substring `bmrc`.
- The four matching aliases remain defined by the existing encrypted Ansible Vault variable `vault_ssh_hosts`.
- Keep generating `~/.ssh/config.d/10-vault-hosts` from `ansible/templates/ssh_config_hosts.j2`.
- Do not hardcode real alias names, hostnames, users, ports, credentials or keys in repository files.
- Do not change SSH behaviour for aliases that do not contain `bmrc`.
- Do not launch a remote command, force a PTY, enable X11 forwarding, change SSH key handling, or change other connection properties as part of this feature.
- This branch replaces the existing root `PLAN.md` contents with this feature plan only on the feature branch. The `kubuntu` branch and its existing `PLAN.md` remain untouched.

## 2. Repository findings

The current SSH provisioning path is:

1. `ansible/site.yml` loads either the production encrypted Vault or a disposable CI variables file.
2. The `vault-ssh.yml` task asserts that `vault_ssh_hosts` is a populated mapping.
3. `ansible/templates/ssh_config_hosts.j2` iterates over the mapping in sorted alias order and writes `Host`, `HostName`, `User`, and optional `Port` entries.
4. Ansible installs that generated file at `/home/jonas/.ssh/config.d/10-vault-hosts`, mode `0600`, and maintains an `Include ~/.ssh/config.d/10-vault-hosts` block near the beginning of `/home/jonas/.ssh/config`.
5. The task runs `/usr/bin/ssh -G <alias>` for each Vault alias and asserts the effective hostname, user and optional port.

Relevant files:

- `ansible/templates/ssh_config_hosts.j2` — rendered per-alias SSH client configuration.
- `ansible/tasks/vault-ssh.yml` — Vault mapping validation, template deployment and `ssh -G` assertions.
- `ansible/site.yml` — Vault loading and SSH task invocation.
- `.github/workflows/update-flake.yml` — integration CI's disposable variables fixture and full Ansible apply for each host profile.
- `scripts/check-static` — syntax, lint and static validation entry point.
- `AGENTS.md` — repository ownership, secret-handling and verification requirements.
- `docs/vault.md` and `docs/vault-migration.md` — documented SSH provisioning and validation behaviour.

The production Vault is encrypted. Its plaintext has not been inspected for this plan; the requested four-alias scope is expressed as a deterministic test of the alias name rather than a list of guessed names.

## 3. Approved behaviour

For each rendered Vault entry whose alias contains `bmrc`, add the OpenSSH client directive:

```sshconfig
SetEnv TERM=xterm
```

The condition is evaluated against the SSH alias key (`host` in the Jinja template), not the destination hostname. It therefore applies to all four BMRC aliases regardless of their individual destination, user or port.

All other aliases retain the existing rendered configuration without this directive.

Use OpenSSH `SetEnv`, rather than `SendEnv`, because the requirement is to explicitly set the value rather than forward the workstation's current value. OpenSSH documents that `TERM` is specially accepted for this purpose and does not require a matching `AcceptEnv` entry on the server. The directive sets an environment value; it is not `RemoteCommand` and does not itself request a pseudo-terminal. Normal SSH PTY allocation behaviour remains unchanged.

References:
- Ubuntu Resolute OpenSSH client manual, `ssh_config(5)`, including `SetEnv`, `SendEnv`, `RequestTTY` and `RemoteCommand`: https://manpages.ubuntu.com/manpages/resolute/man5/ssh_config.5.html
- OpenSSH server manual, `sshd_config(5)`, `AcceptEnv` and the special handling of `TERM`: https://man.openbsd.org/sshd_config.5

## 4. Implementation

### A. Jinja template

1. Preserve the existing sorted iteration and current `Host`, `HostName`, `User`, and optional `Port` output.
2. Add a Jinja conditional scoped to the current alias key. When the alias contains the literal `bmrc` substring, emit exactly one indented `SetEnv TERM=xterm` line inside that alias's `Host` block.
3. Do not use a global `Host *` block, because that would affect unrelated connections.
4. Do not add terminal settings to the Vault schema: the requested rule is based on alias naming and applies uniformly to the four existing entries.
5. Do not edit or regenerate `ansible/vault/secrets.vault`; no production secret or Vault plaintext is needed for this change.

### B. Ansible effective-configuration verification

1. Extend the existing per-alias SSH assertion in `ansible/tasks/vault-ssh.yml`.
2. For aliases containing `bmrc`, assert that `ssh -G <alias>` contains the effective `setenv TERM=xterm` setting.
3. For aliases not containing `bmrc`, assert that this setting is absent. This negative assertion protects non-BMRC aliases from accidental scope expansion.
4. Preserve all current hostname, user and optional port assertions, `no_log`, `diff: false`, check-mode gating, and the final summary that reports only the number of verified aliases.
5. Keep the SSH task's current ordering and Vault-tag behaviour unchanged.

### C. CI fixture and regression coverage

1. Extend the disposable `vault_ssh_hosts` fixture in `.github/workflows/update-flake.yml` with four clearly synthetic aliases containing `bmrc` and at least one synthetic alias without that substring. Give each fixture valid dummy hostname and user data; use distinct dummy hostnames where useful to prove the rule is alias-based.
2. Keep the existing `ci-dummy` coverage or replace it only if equivalent non-BMRC coverage remains.
3. Let the full Ansible integration play exercise the template and the effective `ssh -G` assertions for all fixture aliases under each existing host limit.
4. Add or update static regression coverage only where needed to assert the template's scoped rendering contract. Prefer executable rendering/effective-configuration tests over brittle checks of Jinja source text.
5. Do not add a connection to any real BMRC endpoint in CI. Do not put production aliases, keys, credentials or Vault material in the fixture.

## 5. Validation and acceptance

### Repository checks

- Run `yamllint -c .yamllint .github/workflows/update-flake.yml ansible`.
- Run `ansible-playbook -i ansible/inventory/hosts.yml ansible/site.yml --syntax-check`.
- Run `ansible-playbook -i .github/kubuntu-integration-inventory.yml ansible/site.yml --syntax-check`.
- Run `ansible-lint --offline ansible/site.yml`.
- Run the repository's `bash scripts/check` (including `scripts/check-static`, tree formatting, all-host Nix checks/builds and `nix flake check`) when the development environment is available.
- Exercise the disposable CI fixture through the existing full Ansible integration workflow. Confirm the four BMRC-shaped aliases each resolve to `setenv TERM=xterm` in `ssh -G`, while the non-BMRC alias does not.
- Confirm existing host, user, port and alias verification remains intact.
- Confirm no changes to `flake.lock`, encrypted Vault ciphertext, SSH keys, unrelated files or the `kubuntu` branch.

### Live acceptance on an authorised Kubuntu host

After prerequisites are provisioned, run the normal Ansible check/apply workflow on an authorised host using the production Vault without printing or copying decrypted values.

For each of the four real BMRC aliases:

1. Inspect `ssh -G <alias>` and confirm the effective setting is `setenv TERM=xterm`.
2. Open a normal interactive SSH session using the usual invocation and confirm the remote shell reports `TERM=xterm` (for example, inspect `printf '%s\\n' "$TERM"`).
3. Confirm the remote host has a usable `xterm` terminfo entry (for example, `infocmp xterm`) so applications can interpret the declared terminal type.
4. Confirm the session still behaves as an interactive shell and that no command is launched automatically.
5. Repeat the check after a second apply to confirm idempotence.

Also verify one non-BMRC alias retains its previous terminal behaviour. Record actual results and host coverage; do not claim runtime acceptance from CI or `ssh -G` alone. If a remote endpoint does not provide an `xterm` terminfo entry, report that as a host-side compatibility issue rather than changing terminal packages or remote system configuration within this feature.

### Definition of done

All four BMRC aliases receive the effective `TERM=xterm` setting through the existing Vault-backed template; non-BMRC aliases are unchanged; Ansible checks enforce both positive and negative scope; CI uses only disposable fixtures; existing SSH fields, secrets handling, file permissions and deployment ordering are preserved; and live verification is recorded or explicitly marked pending.

## 6. Rollback and delivery

- Rollback consists of reverting the scoped template and assertion/fixture changes, then re-running the normal Ansible apply to regenerate the managed SSH include. Do not manually edit the generated `10-vault-hosts` file as a durable fix.
- Do not alter, decrypt, or replace production Vault data for rollback.
- Keep the implementation on `feat/bmrc-ssh-term-xterm`; do not merge, deploy or open a PR without separate authorisation.
- Review the final diff against `kubuntu`, run applicable checks, and report every check not run and all live checks still pending.
