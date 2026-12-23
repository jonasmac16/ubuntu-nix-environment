"""Version 1 public storage manifest; pure validation, no host or disk I/O."""

import ipaddress
import json
import posixpath
import re
from pathlib import Path

HOSTS = ("workstation-orcrb", "laptop-xps", "laptop-xps-2in1")
NETWORK = {"nfs", "smb", "sshfs"}
BLOCK = {"internal", "portable"}
CANONICAL = {
    "NAS": NETWORK, "Research": NETWORK, "OneDrive": {"sync"},
    "Nextcloud": {"sync"}, "Archive": BLOCK | NETWORK,
    "Backup": BLOCK | NETWORK, "ExternalSSD": {"portable"},
}
UUID_PATTERNS = {
    "ext4": r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",
    "btrfs": r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",
    "exfat": r"[0-9a-fA-F]{4}-[0-9a-fA-F]{4}",
    "ntfs": r"[0-9a-fA-F]{16}",
}


class ManifestError(ValueError):
    """Diagnostics intentionally omit identity values."""


def require(condition, message):
    if not condition:
        raise ManifestError(message)


def fields(value, required, optional, context):
    require(isinstance(value, dict), f"{context}: expected object")
    require(required <= value.keys() <= required | optional,
            f"{context}: missing or unsupported fields")


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"),
                          object_pairs_hook=unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise ManifestError("cannot read valid storage JSON") from None


def uuid_value(value, filesystem, context):
    require(matches(UUID_PATTERNS[filesystem], value), f"{context}: invalid filesystem UUID")
    return value.upper() if filesystem in ("exfat", "ntfs") else value.lower()


def nfs_source(value, context):
    # Require a normalized absolute export and DNS/IPv4 or bracketed IPv6.
    require(isinstance(value, str), f"{context}: invalid NFS source")
    match = re.fullmatch(r"(\[[0-9a-fA-F:.]+\]|[A-Za-z0-9][A-Za-z0-9.-]*):(/[^\x00-\x1f\x7f\\#]*)", value)
    require(match is not None, f"{context}: invalid NFS source")
    server, export = match.groups()
    require(not export.startswith("//") and posixpath.normpath(export) == export,
            f"{context}: NFS export must be normalized")
    if server.startswith("["):
        try:
            server = f"[{ipaddress.IPv6Address(server[1:-1]).compressed}]"
        except ValueError:
            raise ManifestError(f"{context}: invalid NFS server") from None
    else:
        server = server.lower().rstrip(".")
        require(all(matches(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                    for label in server.split(".")), f"{context}: invalid NFS server")
    return f"{server}:{export}"


def network_source(kind, value, context):
    """Canonical endpoint only; no password, port, shell or mount options."""
    if kind == "nfs":
        return nfs_source(value, context)
    require(isinstance(value, str), f"{context}: invalid network source")
    if kind == "smb":
        match = re.fullmatch(r"//([A-Za-z0-9][A-Za-z0-9.-]*)/([^/\x00-\x1f\x7f\\,#]+)", value)
        require(match is not None, f"{context}: invalid SMB source")
        server, share = match.groups()
        require(share not in (".", "..") and share == share.strip(),
                f"{context}: invalid SMB share")
        server = nfs_source(server + ":/", context).split(":", 1)[0]
        return f"//{server}/{share}"
    require(kind == "sshfs", f"{context}: unsupported network source")
    # Deliberately restrict SSHFS to port 22 and DNS/IPv4. No SSH config
    # aliases, embedded passwords, proxy commands, or arbitrary options.
    match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_.-]*)@([A-Za-z0-9][A-Za-z0-9.-]*):(/[A-Za-z0-9_./ -]*)", value)
    require(match is not None, f"{context}: invalid SSHFS source")
    user, server, path = match.groups()
    normalized = nfs_source(server + ":" + path, context)
    return user + "@" + normalized


def fstab_escape(value):
    """Escape fields, never accept arbitrary fstab lines or shell fragments."""
    require(isinstance(value, str) and not any(ord(c) < 32 or ord(c) == 127 for c in value),
            "invalid fstab field")
    return value.replace("\\", r"\134").replace(" ", r"\040").replace("#", r"\043")


def validate(manifest, identities=None):
    """Return normalized effective backends per host, None for disabled names.

    Without identities, validate the public model and reference collisions only.
    With identities (the runtime storage_identities mapping), require every
    reference to resolve and validate duplicate physical identities globally.
    Never serialize this resolved result into Nix or log it in Vault mode.
    """
    fields(manifest, {"version", "locations"}, set(), "manifest")
    require(type(manifest["version"]) is int and manifest["version"] == 1,
            "unsupported storage manifest version")
    locations = manifest["locations"]
    require(isinstance(locations, dict) and CANONICAL.keys() <= locations.keys(),
            "manifest must include all canonical locations")
    require(identities is None or isinstance(identities, dict), "invalid identity mapping")
    effective = {host: {} for host in HOSTS}
    seen_names = {"storage", "lost+found"}
    seen_sources = {host: set() for host in HOSTS}
    block_sources = {}
    for name, location in locations.items():
        require(matches(r"[A-Za-z][A-Za-z0-9_-]{0,63}", name), "unsafe storage name")
        require(name.lower() not in seen_names, "case collision or reserved storage name")
        require(name in CANONICAL or name.lower() not in {n.lower() for n in CANONICAL},
                "incorrect canonical name case")
        seen_names.add(name.lower())
        fields(location, {"backupExclude", "backends"}, set(), name)
        require(type(location["backupExclude"]) is bool, f"{name}: invalid backup exclusion")
        require(name != "Backup" or location["backupExclude"], "Backup must be excluded")
        require(isinstance(location["backends"], list), f"{name}: expected backend list")
        for host in HOSTS:
            effective[host][name] = None
        for backend in location["backends"]:
            require(isinstance(backend, dict), f"{name}: invalid backend")
            kind = backend.get("kind")
            require(isinstance(kind, str) and kind in CANONICAL.get(name, BLOCK | NETWORK),
                    f"{name}: unsupported backend")
            required = {"kind", "hosts"}
            optional = set()
            if kind in BLOCK:
                required |= {"filesystem"}
                optional |= {"uuid", "identityRef", "mountPolicy", "options", "dump", "passNo"}
            elif kind in NETWORK:
                required |= {"sourceRef"}
                optional |= {"mountPolicy", "options"}
                if kind == "nfs":
                    required.add("nfsVersion")
                elif kind == "smb":
                    required |= {"smbVersion", "credentialRef"}
                else:
                    required.add("credentialRef")
            else:
                required |= {"client"}
            fields(backend, required, optional, name)
            hosts = backend["hosts"]
            hosts = list(HOSTS) if hosts == "all-personal" else hosts
            require(isinstance(hosts, list) and hosts and all(isinstance(h, str) and h in HOSTS for h in hosts),
                    f"{name}: invalid host scope")
            require(len(hosts) == len(set(hosts)) and (kind != "internal" or len(hosts) == 1),
                    f"{name}: duplicate hosts or nonlocal internal drive")
            normalized = dict(backend, hosts=list(hosts))
            source = None
            if kind == "sync":
                require(name != "Nextcloud", "Nextcloud integration deferred; leave disabled")
                require(backend["client"] == name.lower(), f"{name}: invalid sync client")
            else:
                policy = backend.get("mountPolicy", "always" if kind == "internal" else "on-demand")
                require(policy in ("always", "on-demand"), f"{name}: invalid mount policy")
                normalized["mountPolicy"] = policy
                options = backend.get("options", {})
                flags = {"readOnly", "nosuid", "nodev", "noexec", "noatime"}
                filesystem = backend.get("filesystem")
                extra = {"subvolume"} if filesystem == "btrfs" else set()
                if filesystem in ("exfat", "ntfs"):
                    extra |= {"fileMask", "directoryMask"}
                fields(options, set(), flags | extra, f"{name} options")
                require(all(type(options[k]) is bool for k in options.keys() & flags),
                        f"{name}: mount flags must be boolean")
                if "subvolume" in options:
                    require(matches(r"[A-Za-z0-9_@-]+(?:/[A-Za-z0-9_@-]+)*", options["subvolume"]),
                            f"{name}: unsafe Btrfs subvolume")
                for key in options.keys() & {"fileMask", "directoryMask"}:
                    require(matches(r"0[0-7]{3}", options[key]), f"{name}: invalid permission mask")
                normalized["options"] = dict(options)
                if kind in BLOCK:
                    require(isinstance(filesystem, str) and filesystem in UUID_PATTERNS,
                            f"{name}: unsupported filesystem")
                    require(("uuid" in backend) != ("identityRef" in backend),
                            f"{name}: specify exactly one UUID or identity reference")
                    dump = backend.get("dump", 0)
                    pass_no = backend.get("passNo", 2 if filesystem == "ext4" else 0)
                    require(type(dump) is int and dump in (0, 1) and type(pass_no) is int
                            and pass_no in ((0, 2) if filesystem == "ext4" else (0,)),
                            f"{name}: invalid dump/fsck policy")
                    normalized.update(dump=dump, passNo=pass_no)
                    if "uuid" in backend:
                        source = ("uuid", uuid_value(backend["uuid"], filesystem, name))
                    else:
                        ref = backend["identityRef"]
                        require(matches(r"[A-Za-z][A-Za-z0-9_-]{0,63}", ref), f"{name}: invalid identity reference")
                        source = ("ref", ref) if identities is None else (
                            "uuid", uuid_value(identities.get(ref), filesystem, name))
                    previous = block_sources.setdefault(source, [])
                    require(not previous or (kind != "portable" and all(k != "portable" for k in previous)),
                            f"{name}: portable identity must be registered only once")
                    previous.append(kind)
                else:
                    ref = backend["sourceRef"]
                    require(matches(r"[A-Za-z][A-Za-z0-9_-]{0,63}", ref), f"{name}: invalid source reference")
                    if kind == "nfs":
                        require(backend["nfsVersion"] in ("3", "4", "4.0", "4.1", "4.2"), f"{name}: invalid NFS version")
                    else:
                        require(matches(r"[A-Za-z][A-Za-z0-9_-]{0,63}", backend["credentialRef"]),
                                f"{name}: invalid credential reference")
                        if kind == "smb":
                            require(backend["smbVersion"] in ("3.0", "3.1.1"), f"{name}: SMB3 required")
                        # These backends must retain local permission checks.
                        require(not any(options.get(k) is False for k in ("nosuid", "nodev")),
                                f"{name}: authenticated network mount requires nosuid and nodev")
                    source = (kind + "-ref", ref) if identities is None else (
                        kind, network_source(kind, identities.get(ref), name))
                if source[0] in NETWORK | {"uuid"}:
                    normalized["source"] = source[1]
            for host in hosts:
                require(effective[host][name] is None, f"{name}: overlapping host backends")
                if source is not None:
                    collision = (source[0], source[1].casefold()) if source[0] == "smb" else source
                    require(collision not in seen_sources[host], f"{name}: duplicate source on {host}")
                    seen_sources[host].add(collision)
                effective[host][name] = normalized
    return effective


def exclusions(manifest):
    validate(manifest)
    return [f"Storage/{name}" for name, location in manifest["locations"].items()
            if location["backupExclude"]]
