# Legacy Ansible Vault migration

The encrypted file ansible/vault/secrets.vault is copied byte-for-byte from
the old ubuntu_nix_setup repository. It is loaded at runtime only, not from
inventory group_vars, so syntax checks and Nix builds need no password.
The existing Ansible Vault password works unchanged. The apply script uses
~/.ansible/vault_pass when present, otherwise prompts, unless an explicit
vault option or environment configuration is supplied. Protect the password
file with chmod 600; never commit it. Bitwarden remains the long-term secret
authority. The encrypted ciphertext is an explicitly requested exception.

All hosts receive Home-WiFi and Work-WiFi if their vault values exist,
the AnyConnect profile and conditional Tailscale enrollment. An existing
authenticated tailnet is not reconfigured. SSH host aliases are included
before existing config rules. Per-host SSH keys are installed when present;
the legacy shared private-key fallback is retained only for the two original
hosts and deliberately not applied to new hosts, to avoid copying a different machine's identity. Back up any existing
id_ed25519 and id_ed25519.pub before first apply; the per-host key takes
precedence. The new 2-in-1 may need its own key entry in the vault.
Secrets are suppressed in task logging and diffs. NetworkManager and SSH
persist their normal credential files; the Tailscale auth key is transient.

Run scripts/apply HOST --check first. Secret-writing network/SSH tasks are
skipped in check mode, but the vault is loaded to verify the password.
Set -e vault_provisioning_enabled=false to skip vault tasks; supply an
explicit vault option or environment configuration if avoiding the prompt.
No production credentials are required by CI.

Legacy NAS SMB/NFS definitions are copied as commented tasks in
ansible/tasks/network-shares.yml, with commented variables in
ansible/group_vars/all/network-shares.yml and example disabled Home Manager
links in home/network-shares.nix. No shares are mounted or enabled.
Before enabling, review mount paths, credentials, UID/GID, systemd unit
names, NFS soft-mount risks, and any existing automounts. Remove the empty
list/map placeholders when uncommenting. No live provisioning was tested.

## Host Cachix cache

The public cache needs only its verified signing key, not a read or write token.
Obtain the public key from the cache owner's Cachix dashboard (or inspect
`https://cachix.org/api/v1/cache/ubuntu-nix-environment` and verify it against
that dashboard). On a trusted local machine, run:

```sh
nix develop --command ansible-vault edit ansible/vault/secrets.vault
````

Add the YAML variable `vault_cachix_public_key` with the full verified
`ubuntu-nix-environment.cachix.org-1:...` signing key as a quoted string.
Save the encrypted Vault, then run a full apply on each host:

```sh
./scripts/apply "$(hostname -s)" --check --diff
./scripts/apply "$(hostname -s)"
nix config show | grep -E '^(substituters|trusted-public-keys) ='
```

Ansible appends a managed block to /etc/nix/nix.conf, preserving existing
settings and backing up the file when changed. It restarts nix-daemon only
when the block changes, before the Home Manager build. Avoid running other
Nix builds during the first apply. Missing Vault key leaves existing cache
settings untouched (including in CI); malformed keys fail provisioning.
The first bootstrap/development shell may still use upstream caches before
Ansible runs. No cache write token belongs on a host. To disable the cache,
remove the managed block manually and restart nix-daemon; removing the Vault
variable alone does not remove existing trust.


## Unified storage credentials

Use the existing encrypted Vault for unattended system-level mounts.
See [network storage setup](storage-network.md) for `storage_identities`
(endpoint/UUID references) and `storage_credentials` (SMB login or
dedicated SSHFS key and verified host key). These are runtime-only
variables, never Nix inputs. Bitwarden remains the user-space password
authority; systemd must not depend on an unlocked Bitwarden session.
Do not edit production Vault or enable shares until the storage feature
is complete and separately authorized for deployment.
