# Legacy Ansible Vault migration

The encrypted vault is copied unchanged from ubuntu_nix_setup commit
47049bc7f585a5c412d807ae03b3135be365e1de, ansible/group_vars/all/secrets.yml, to ansible/vault/secrets.vault (the sole active vault).
It is included explicitly during execution so syntax/list/CI checks do not
need the production password. The pinned Ansible distribution supplies
community.general.nmcli; verify collection availability in the dev shell.
No plaintext secrets are committed or emitted in task logs/diffs.

Run scripts/apply HOST; it prompts for the vault password unless
~/.ansible/vault_pass exists or explicit vault CLI options are provided.
Keep that file outside the repository with mode 0600. The same password
as the old vault is required. No password was obtained or tested here.

The playbook provisions Home-WiFi (priority 10), Work-WiFi, AnyConnect
gateway/user-agent, and joins Tailscale only when the backend needs login
and a key exists. It retains the existing signed Tailscale package source.
SSH key selection uses the original per-host mapping with legacy fallback.
Existing private/public keys are not overwritten; review pair consistency
if one already exists. SSH host aliases are restored with the original
template and a managed Include at the beginning of the SSH config.

NAS NFS/SMB mount variables, credential file, automount units, packages and
home symlinks remain commented out. Review paths, credential storage,
NFS soft-mount data integrity risk and uid/gid before enabling.
No NAS mount or credential file is created by this change.

Runtime validation requires the original vault password and actual target
hosts. The old vault may not contain a key for laptop-xps-2in1; inspect
the mappings locally before use. Do not paste decrypted vault contents
into logs or chat.

SSH provisioning now runs immediately after vault loading, before Wi-Fi,
VPN, Tailscale and camera provisioning, so a later failure cannot prevent
alias generation. To repair SSH only, run scripts/apply HOST --tags vault_ssh
(note this still runs the wrapper's preflight and Home Manager activation),
or run the playbook directly with --tags vault_ssh and the vault password.
The effective OpenSSH configuration is checked with ssh -G for each alias;
only the count of verified aliases is printed. Check mode skips SSH writes.
