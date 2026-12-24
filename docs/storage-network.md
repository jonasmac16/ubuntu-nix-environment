# Unified storage: network share setup

**Implementation status:** initial privileged integration is connected; enabled-backend CI and live verification remain outstanding. Do not configure real shares yet. NFS, SMB3 and SSHFS manifest validation, fstab
candidate rendering, credential serialization and migration preview are
implemented. Read-only Ansible runtime validation and a root-only new credential
bundle publication primitive are also implemented. Network systemd activation/rollback orchestration is implemented with
mocked test fixtures, but not wired to the privileged transaction. Credential
rotation, actual fstab publication and live verification remain pending. The
production manifest is disabled. Do not apply enabled examples yet.

## Ownership and prerequisites

Ansible owns privileged mounts and root-only credential files. Home Manager
reads only the public manifest, supplies the user-space storage commands
and OneDrive configuration, and does not mount these shares. Kubuntu owns
systemd, mount helpers and FUSE. The HPC profile is excluded. Nextcloud
is deferred. The required distro packages are nfs-common (NFS), cifs-utils
(SMB) and sshfs (SSHFS); verify availability on the target Kubuntu release
before provisioning. Install only packages needed by the assigned backends.
Do not install a second desktop stack or change global udisks behavior.

## 1. Choose a logical name and host scope

Edit `storage/locations.json` in a trusted checkout. Each logical name
has a `backupExclude` boolean and `backends` list. NAS, Research, Archive,
Backup and additional safe names may use any of the three network protocols.
A location may have different backends on disjoint hosts; never configure
multiple backends for one name on the same host. `all-personal` means
workstation-orcrb, laptop-xps and laptop-xps-2in1. An empty backend list
means disabled, with a protected non-writable placeholder.

The following is a **synthetic excerpt** of the locations object, not a
complete replacement manifest. Retain all seven canonical names and
review existing registrations. All domains are intentionally invalid.

```json
{
  "NAS": {
    "backupExclude": true,
    "backends": [
      {
        "kind": "nfs",
        "hosts": "all-personal",
        "sourceRef": "nas-export",
        "nfsVersion": "4.2"
      }
    ]
  },
  "Research": {
    "backupExclude": true,
    "backends": [
      {
        "kind": "smb",
        "hosts": ["workstation-orcrb"],
        "sourceRef": "research-smb",
        "credentialRef": "research-smb-login",
        "smbVersion": "3.1.1"
      },
      {
        "kind": "sshfs",
        "hosts": ["laptop-xps", "laptop-xps-2in1"],
        "sourceRef": "research-ssh",
        "credentialRef": "research-ssh-key"
      }
    ]
  }
}
```

Network backends default to on-demand; set `"mountPolicy": "always"`
only when reviewed. Optional `options` supports boolean readOnly,
nosuid, nodev, noexec and noatime. SMB/SSHFS require nosuid/nodev;
arbitrary mount options are rejected. Backup must always be excluded.
To register another network share, add a distinct safe name rather than
nesting mounts or using symlinks.

## 2. Configure server access and the encrypted Vault

Use a trusted local terminal and the existing Vault password workflow:

```sh
nix develop --command ansible-vault edit ansible/vault/secrets.vault
```

Do not run ansible-vault decrypt on the checkout. Do not copy actual
secrets into Git, Nix, chat, shell history, command arguments or CI.
Merge the following **illustrative** mappings into the existing encrypted
YAML, preserving unrelated variables. The example key and password
placeholders are not valid credentials.

```yaml
storage_identities:
  nas-export: "nas.example.invalid:/export/data"
  research-smb: "//files.example.invalid/Research"
  research-ssh: "storage-reader@ssh.example.invalid:/srv/research"
storage_credentials:
  research-smb-login:
    username: "storage-user"
    password: "REPLACE LOCALLY"
    # domain: "OPTIONAL-DOMAIN"
  research-ssh-key:
    privateKey: |
      -----BEGIN OPENSSH PRIVATE KEY-----
      REPLACE WITH DEDICATED KEY
      -----END OPENSSH PRIVATE KEY-----
    knownHosts: |
      ssh.example.invalid ssh-ed25519 REPLACE_WITH_VERIFIED_PUBLIC_HOST_KEY
```

### NFS

Configure the server export and firewall for the authorized clients,
verify the NFS version and UID/GID mapping, and preserve root squashing.
Conventional sec=sys uses client UID/GID and server-side authorization,
not a password. It is not encrypted authentication; use a trusted network
or VPN. Kerberos NFS is not implemented. NFS uses hard semantics, so
initial mount attempts can be bounded but I/O after a network outage
may block indefinitely. Do not use soft mounts as a workaround.

### SMB3

Use a least-privilege share account, preferably separate from an
administrator. Confirm server support for SMB 3.0 or 3.1.1 and SMB
encryption (seal). SMB1, plaintext password mount options and guest
fallback are not supported. The candidate uses a credentials file at
`/etc/unified-storage/credentials/NAME/smb`, intended root:root 0600
under root:root 0700 directories. The password is not in fstab. Local
UID/GID mapping and file/dir masks restrict ordinary local access;
server-side ACLs remain authoritative. Passwords with commas and equals
signs are serialized in the credentials file, not mount options; control
characters and leading/trailing whitespace are rejected.

### SSHFS

Use a dedicated least-privilege remote account and SSH key for each
share or host as appropriate. Generate and authorize the key on a
trusted machine; do not reuse the personal Vault-restored SSH key.
For unattended mounts, the dedicated key must work noninteractively
without a passphrase prompt; restrict its server-side permissions and
protect it on disk. Verify the server's host-key fingerprint against
an independently trusted source (administrator/console). ssh-keyscan
alone does not authenticate a server. The initial implementation
accepts DNS/IPv4, port 22, a simple username and absolute normalized
remote path. It requires one exact un-hashed known_hosts line with the
verified host key, not a wildcard or trust-on-first-use.

The candidate uses `/etc/unified-storage/credentials/NAME/identity`
and `known_hosts` with root-only permissions. It bypasses the root
SSH config, requires strict host-key checking, disables agent/password
fallback, and uses batch mode. FUSE allow_other is required for the
personal account to access a root-mounted filesystem; default_permissions,
UID/GID mapping and restrictive umask constrain local access. Verify
actual server permissions and local isolation on the target. SSHFS
uses an SSH transport, not a network filesystem with NFS semantics;
do not assume reconnect or bounded I/O after disconnect. Never turn off
host-key checking to fix an error.

## 3. Review and verify before deployment

Until the implementation is complete, use only synthetic fixtures:

```sh
python3 -B scripts/test-storage.py -v
python3 -B scripts/test-storage-network.py -v
python3 -B scripts/test-storage-runtime.py -v
python3 -B scripts/test-storage-credentials.py -v
python3 -B scripts/test-storage-activation.py -v
python3 -B scripts/test-storage-fstab.py -v
python3 -B scripts/test-storage-migration.py -v
./scripts/check
```

The provisioning workflow validates resolved identities and credentials
without logging them, check existing fstab/mounts/units and anchors,
stage and verify the candidate, install only needed packages and
credential files, then reload systemd and mount/arm only the selected
units. Check mode does not create anchors or activate mounts; full distro
candidate validation follows anchor creation during an authorized apply. Existing entries require explicit adoption/migration; routine
apply must never relocate a live mount. The current feature supports fresh enabled mount backends through Ansible, pending verification. Do not manually uncomment the old
network-shares tasks or run mount -a.

After implementation verification and separate live authorization, review
the manifest and encrypted Vault diff, commit only reviewed public data
and encrypted ciphertext, distribute to the intended hosts, and run
`./scripts/apply "$(hostname -s)" --check --diff` before a reviewed full
apply. Confirm no writable fallback when offline. Use the local
`storage status`, `findmnt` and `systemctl status` for diagnostics;
the storage require command checks exact network source/type against a
root-owned runtime identity projection when available. Its privileged publisher is connected; absent or stale metadata fails closed. Never publish endpoint or credential details from logs.

## 4. Rotation, removal and recovery

Rotate the server credential and encrypted Vault entry together; stop
consumers and the intended automount/mount safely before replacing
credential material when required. Reapply the reviewed configuration
and verify the actual source and access. Never force or lazy unmount a
busy share. SSH host-key changes require independent re-verification;
do not automatically accept a replacement. On removal, disable the
registration and clean up only the feature-owned mount and credential
files after safe unmount; preserve unrelated configuration and data.
The initial privileged transaction/rollback and inactive cleanup are implemented; rotation and live verification remain pending. Root-only files remain sensitive at rest; exclude them from
unencrypted backups and protect the host and Vault password. Bitwarden
may remain the human password authority, but no interactive secret
retrieval occurs during boot or automount.

### Integration progress (2026-12-24)

The Ansible playbook now calls the initial privileged convergence helper
for fresh registrations. The earlier preview-only status is superseded for
this path, but live enabled-backend verification, migration, rotation and
cleanup remain outstanding. Do not enable real shares until these gates
are reviewed and the enrollment-ready status is confirmed.
