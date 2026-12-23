"""Pure fstab candidate planning. No mounts, writes or service operations."""

from dataclasses import dataclass
import posixpath
import re
import subprocess

from manifest import NETWORK, fstab_escape, network_source, require

MARKER = "# unified-storage: "
NAME = r"[A-Za-z][A-Za-z0-9_-]{0,63}"


@dataclass(frozen=True)
class Entry:
    source: str
    target: str
    filesystem: str
    options: str
    dump: int = 0
    pass_no: int = 0

    def line(self):
        return "\t".join(fstab_escape(str(value)) for value in (
            self.source, self.target, self.filesystem, self.options, self.dump, self.pass_no)) + "\n"


@dataclass(frozen=True)
class Record:
    entry: Entry
    line: int
    owner: str | None = None


def unescape(value):
    return re.sub(r"\\(040|011|134|043)", lambda m: chr(int(m[1], 8)), value)


def parse(text):
    """Parse fixture/candidate entries without normalizing unrelated lines.

    Privileged callers must independently cross-check with distro findmnt.
    Malformed or orphaned ownership markers are not silently repaired.
    """
    lines = text.splitlines(keepends=True)
    records = []
    owner = None
    names = set()
    for index, line in enumerate(lines):
        if line.startswith(MARKER):
            name = line[len(MARKER):].rstrip("\r\n")
            require(owner is None and re.fullmatch(NAME, name) and name not in names,
                    "invalid or duplicate storage ownership marker")
            owner = name
            names.add(name)
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            require(owner is None, "orphaned storage ownership marker")
            continue
        tokens = line.split()
        for i, token in enumerate(tokens):
            if token.startswith("#"):
                tokens = tokens[:i]
                break
        require(4 <= len(tokens) <= 6, "unsupported fstab entry; review manually")
        tokens += ["0"] * (6 - len(tokens))
        require(all(re.fullmatch(r"[0-9]+", v) for v in tokens[4:]), "invalid fstab dump/pass fields")
        entry = Entry(*(unescape(v) for v in tokens[:4]), int(tokens[4]), int(tokens[5]))
        records.append(Record(entry, index, owner))
        owner = None
    require(owner is None, "orphaned storage ownership marker")
    return lines, records


def target_for(home, name):
    require(isinstance(home, str) and home.startswith("/") and home != "/"
            and posixpath.normpath(home) == home and not home.startswith("//"), "invalid account home")
    require(isinstance(name, str) and re.fullmatch(NAME, name), "invalid storage name")
    return f"{home}/Storage/{name}"


def render(home, name, backend, uid, gid):
    """Render a validated, resolved mount backend; not a live capability check."""
    require(type(uid) is int and uid > 0 and type(gid) is int and gid > 0, "invalid account UID/GID")
    kind = backend["kind"]
    require(kind in NETWORK | {"internal", "portable"} and "source" in backend,
            "mount backend must be resolved")
    policy = backend["mountPolicy"]
    require(policy in ("always", "on-demand"), "invalid mount policy")
    opts = ["defaults", "nofail", "x-systemd.mount-timeout=30s"]
    if policy == "on-demand":
        opts.append("x-systemd.automount")
    if kind == "nfs":
        filesystem = "nfs"
        source = backend["source"]
        opts.extend(["_netdev", "hard", "vers=" + backend["nfsVersion"]])
        dump = pass_no = 0
    elif kind in ("smb", "sshfs"):
        from network import credential_paths
        paths = credential_paths(name, kind)
        source = backend["source"]
        dump = pass_no = 0
        opts.extend(["_netdev", "nosuid", "nodev"])
        if kind == "smb":
            filesystem = "cifs"
            opts.extend(["vers=" + backend["smbVersion"], "seal",
                         "credentials=" + paths["credentials"], f"uid={uid}", f"gid={gid}",
                         "forceuid", "forcegid", "file_mode=0600", "dir_mode=0700"])
        else:
            filesystem = "fuse.sshfs"
            opts.extend(["allow_other", "default_permissions", f"uid={uid}", f"gid={gid}", "umask=0077",
                         "ssh_command=/usr/bin/ssh -F /dev/null",
                         "IdentityFile=" + paths["identity"], "UserKnownHostsFile=" + paths["known_hosts"],
                         "GlobalKnownHostsFile=/dev/null", "StrictHostKeyChecking=yes",
                         "BatchMode=yes", "IdentitiesOnly=yes", "IdentityAgent=none",
                         "PasswordAuthentication=no", "KbdInteractiveAuthentication=no",
                         "ConnectTimeout=10", "ServerAliveInterval=15", "ServerAliveCountMax=3"])
    else:
        filesystem = backend["filesystem"]
        source = "UUID=" + backend["source"]
        opts.append("x-systemd.device-timeout=5s")
        dump, pass_no = backend["dump"], backend["passNo"]
    options = backend["options"]
    for key, option in (("readOnly", "ro"), ("nosuid", "nosuid"), ("nodev", "nodev"),
                        ("noexec", "noexec"), ("noatime", "noatime")):
        if options.get(key) and option not in opts:
            opts.append(option)
    if filesystem in ("exfat", "ntfs"):
        # NTFS uses the explicit kernel driver; availability must be checked
        # before provisioning. Do not silently fall back to a FUSE driver.
        filesystem = "ntfs3" if filesystem == "ntfs" else filesystem
        opts.extend([f"uid={uid}", f"gid={gid}", "fmask=" + options.get("fileMask", "0177"),
                     "dmask=" + options.get("directoryMask", "0077")])
    if "subvolume" in options:
        opts.append("subvol=" + options["subvolume"])
    return Entry(source, target_for(home, name), filesystem, ",".join(opts), dump, pass_no)


def unit_name(target, suffix):
    require(suffix in ("mount", "automount"), "invalid unit suffix")
    return subprocess.run(["/usr/bin/systemd-escape", "--path", "--suffix=" + suffix, target],
                          check=True, capture_output=True, text=True).stdout.strip()


def source_key(entry, resolve_alias):
    if entry.source.startswith("UUID="):
        return ("uuid", entry.source[5:].lower())
    if entry.filesystem in ("nfs", "nfs4"):
        return ("nfs", network_source("nfs", entry.source, "fstab"))
    if entry.filesystem in ("cifs", "smb3"):
        return ("smb", network_source("smb", entry.source, "fstab").casefold())
    if entry.filesystem in ("fuse.sshfs", "sshfs"):
        source = entry.source.removeprefix("sshfs#")
        return ("sshfs", network_source("sshfs", source, "fstab"))
    if entry.source.startswith(("LABEL=", "PARTUUID=", "PARTLABEL=", "/dev/")):
        uuid = resolve_alias(entry.source)
        require(isinstance(uuid, str) and uuid, "unresolved fstab device alias; review before changing storage")
        return ("uuid", uuid.lower())
    return ("other", entry.source)


def candidate(text, home, desired, active_targets, resolve_alias):
    """Plan ordinary convergence; never adopt or move an unmanaged entry.

    desired maps logical names to rendered Entry objects. active_targets is
    a non-triggering mount-table snapshot (including autofs). resolve_alias
    must use trusted device discovery. The caller must check live identities,
    foreign units, ancestry, races and candidate validity before mutation.
    """
    lines, records = parse(text)
    root = home + "/Storage"
    owned = {}
    desired_sources = {}
    for name, entry in desired.items():
        require(entry.target == target_for(home, name), "unexpected desired mount target")
        key = source_key(entry, resolve_alias)
        require(key not in desired_sources, "duplicate desired mount source")
        desired_sources[key] = name
    for record in records:
        entry = record.entry
        if record.owner is not None:
            require(entry.target == target_for(home, record.owner), "managed entry target changed; review manually")
            require(record.owner not in owned, "duplicate managed entry")
            owned[record.owner] = record
        else:
            require(not (entry.target == root or entry.target.startswith(root + "/")),
                    "foreign fstab entry in Storage; explicit adoption or migration required")
            if desired_sources:
                # Only inspect block aliases when a block backend is desired.
                block = any(k[0] == "uuid" for k in desired_sources)
                alias = entry.source.startswith(("LABEL=", "PARTUUID=", "PARTLABEL=", "/dev/"))
                if not alias or block:
                    require(source_key(entry, resolve_alias) not in desired_sources,
                            "foreign fstab source; explicit adoption or migration required")
    changes = {}
    for name, record in owned.items():
        replacement = desired.get(name)
        if replacement != record.entry:
            require(not any(t == record.entry.target or t.startswith(record.entry.target + "/")
                            for t in active_targets), "managed mount is active; explicit safe cleanup required")
            if replacement is None:
                changes[record.line - 1] = ""
                changes[record.line] = ""
            else:
                changes[record.line] = replacement.line()
    result = "".join(changes.get(i, line) for i, line in enumerate(lines))
    for name, entry in desired.items():
        if name in owned:
            continue
        require(not any(t == root or t == entry.target or t.startswith(entry.target + "/")
                        for t in active_targets), "foreign active mount; explicit adoption or migration required")
        if result and not result.endswith("\n"):
            result += "\n"
        result += MARKER + name + "\n" + entry.line()
    # Reparse the candidate and ensure no duplicate managed source or target.
    _, final = parse(result)
    managed = [r for r in final if r.owner is not None]
    require(len({r.entry.target for r in managed}) == len(managed), "duplicate managed target")
    require(len({source_key(r.entry, resolve_alias) for r in managed}) == len(managed),
            "duplicate managed source")
    return result
