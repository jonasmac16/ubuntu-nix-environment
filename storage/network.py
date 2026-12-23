"""Authenticated network mount credential planning; no filesystem writes.

The caller must provision these files as root in a trusted 0700 directory,
validate SSH keys with distro ssh-keygen, and handle rotation/rollback.
Never log or serialize the returned credential bytes into Nix or Git.
"""

import base64
import binascii
import re

from manifest import fields, matches, network_source, require

ROOT = "/etc/unified-storage/credentials"


def credential_paths(name, kind):
    require(matches(r"[A-Za-z][A-Za-z0-9_-]{0,63}", name), "invalid credential location")
    root = f"{ROOT}/{name}"
    if kind == "smb":
        return {"credentials": root + "/smb"}
    require(kind == "sshfs", "unsupported credential kind")
    return {"identity": root + "/identity", "known_hosts": root + "/known_hosts"}


def one_line(value):
    return isinstance(value, str) and bool(value) and value == value.strip() and not any(
        ord(c) < 32 or ord(c) == 127 for c in value)


def credential_files(name, backend, credentials):
    """Return path -> bytes for a validated backend, with redacted errors."""
    kind = backend["kind"]
    if kind not in ("smb", "sshfs"):
        return {}
    require(isinstance(credentials, dict), "invalid storage credential mapping")
    item = credentials.get(backend["credentialRef"])
    paths = credential_paths(name, kind)
    if kind == "smb":
        fields(item, {"username", "password"}, {"domain"}, "SMB credential")
        require(all(one_line(v) for v in item.values()), "invalid SMB credential field")
        # mount.cifs credentials file syntax is line-based; passwords can
        # contain commas and equals signs without becoming mount options.
        return {paths["credentials"]: "".join(f"{key}={item[key]}\n"
                for key in ("username", "password", "domain") if key in item).encode()}
    fields(item, {"privateKey", "knownHosts"}, set(), "SSHFS credential")
    key = item["privateKey"]
    require(isinstance(key, str) and key.startswith("-----BEGIN OPENSSH PRIVATE KEY-----\n")
            and key.endswith("-----END OPENSSH PRIVATE KEY-----\n")
            and "\r" not in key and "\0" not in key,
            "invalid SSHFS private key format")
    # Only a dedicated, explicitly pinned, un-hashed host entry for the
    # exact server is accepted. Cryptographic key validity is checked later
    # with ssh-keygen; never use ssh-keyscan alone as trust establishment.
    source = network_source("sshfs", backend.get("source"), name)
    host = source.split("@", 1)[1].split(":", 1)[0]
    known = item["knownHosts"]
    require(isinstance(known, str) and known.endswith("\n") and "\r" not in known
            and "\0" not in known, "invalid SSHFS known hosts")
    lines = known.splitlines()
    require(len(lines) == 1, "SSHFS requires exactly one verified host key")
    parts = lines[0].split()
    require(len(parts) == 3 and parts[0] == host and parts[1] in
            ("ssh-ed25519", "ecdsa-sha2-nistp256", "ecdsa-sha2-nistp384", "ecdsa-sha2-nistp521", "ssh-rsa"),
            "SSHFS host key does not match endpoint")
    try:
        require(bool(base64.b64decode(parts[2], validate=True)), "invalid SSHFS host key encoding")
    except (ValueError, binascii.Error):
        require(False, "invalid SSHFS host key encoding")
    return {paths["identity"]: key.encode(), paths["known_hosts"]: known.encode()}
