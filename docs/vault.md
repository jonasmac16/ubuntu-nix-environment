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

NAS SMB/NFS definitions are copied as commented tasks in
ansible/tasks/network-shares.yml, with commented variables in
ansible/group_vars/all/network-shares.yml and example disabled Home Manager
links in home/network-shares.nix. No shares are mounted or enabled.
Before enabling, review mount paths, credentials, UID/GID, systemd unit
names, NFS soft-mount risks, and any existing automounts. Remove the empty
list/map placeholders when uncommenting. No live provisioning was tested.
