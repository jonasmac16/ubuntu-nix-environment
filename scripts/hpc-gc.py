"""Conservative GC for the pinned, unbundled nix-portable v012 runtime."""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
import zipfile

GEN = re.compile(r"generation-[0-9]+-[0-9]+")
STORE = re.compile(r"/nix/store/[0-9a-z]{32}-[^/\s]+")
CERT = re.compile(r"[0-9a-z]{32}-(?:nss-)?cacert(?:-.*)?")
NIX = re.compile(r"[0-9a-z]{32}-nix-2\.20\.6")
ROOT_BASE = "/nix/var/nix/gcroots/bmrc-hpc"


def owned_dir(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError("Unsafe directory: " + str(path))


def target(path):
    if not path.is_symlink() or path.lstat().st_uid != os.getuid():
        raise ValueError("Expected owned symlink: " + str(path))
    return os.readlink(path)


def store_target(value, physical, generation=False):
    if not STORE.fullmatch(value):
        raise ValueError("Invalid store path: " + value)
    if generation and not value.endswith("-home-manager-generation"):
        raise ValueError("Not a Home Manager generation: " + value)
    owned_dir(physical / Path(value).name)
    return value


def plan(state, runtime):
    owned_dir(state)
    owned_dir(runtime)
    physical = runtime / "nix/store"
    owned_dir(runtime / "nix")
    owned_dir(physical)
    keep = {}
    roots = {}
    for label in ("current", "previous"):
        pointer = state / label
        if label == "previous" and not os.path.lexists(pointer):
            continue
        link = Path(target(pointer))
        if not link.is_absolute() or link.parent.resolve() != state.resolve() or not GEN.fullmatch(link.name):
            raise ValueError("Invalid generation pointer: " + str(pointer))
        value = store_target(target(state / link.name), physical, generation=True)
        keep[link.name] = value
        roots[label] = value

    obsolete = {}
    for link in sorted(state.glob("generation-*")):
        if not GEN.fullmatch(link.name):
            raise ValueError("Unexpected generation name: " + str(link))
        value = target(link)
        if not STORE.fullmatch(value) or not value.endswith("-home-manager-generation"):
            raise ValueError("Invalid generation link: " + str(link))
        if link.name not in keep:
            obsolete[link] = value

    # Upstream v012 storeTar contains nix, nixpkgsSrc and cacert plus
    # their closures (no bundled application in the pinned release).
    # Protect these explicitly rather than relying on launcher re-extraction.
    nix = [p for p in physical.iterdir() if NIX.fullmatch(p.name)
           and all(os.access(p / "bin" / cmd, os.X_OK)
                   for cmd in ("nix", "nix-build", "nix-env", "nix-store"))]
    if len(nix) != 1:
        raise ValueError("Expected exactly one complete bundled Nix 2.20.6 package")
    roots["bootstrap-nix"] = store_target("/nix/store/" + nix[0].name, physical)
    owned_dir(runtime / "channels")
    roots["bootstrap-channel"] = store_target(target(runtime / "channels/nixpkgs"), physical)
    # Store entries also include .drv files and certificate build inputs.
    # Only installed certificate outputs containing the actual bundle qualify.
    certs = sorted(
        p for p in physical.iterdir()
        if CERT.fullmatch(p.name)
        and not p.name.endswith(".drv")
        and p.is_dir()
        and not p.is_symlink()
        and (p / "etc/ssl/certs/ca-bundle.crt").is_file()
    )
    if not certs:
        raise ValueError("Cannot identify bundled CA certificate package")
    for cert in certs:
        roots["bootstrap-cert-" + cert.name] = store_target("/nix/store/" + cert.name, physical)
    return keep, obsolete, roots


def install_roots(runtime, roots):
    parent = runtime / "nix/var/nix/gcroots"
    for directory in (runtime / "nix/var", runtime / "nix/var/nix", parent):
        owned_dir(directory)
    directory = parent / "bmrc-hpc"
    if not os.path.lexists(directory):
        directory.mkdir(mode=0o700)
    owned_dir(directory)
    if directory.stat().st_mode & 0o077:
        raise ValueError("GC root directory must be private")
    # Validate all existing managed destinations before changing any.
    for name in roots:
        link = directory / name
        if os.path.lexists(link) and not STORE.fullmatch(target(link)):
            raise ValueError("Unexpected managed root: " + str(link))
    for name, value in roots.items():
        link = directory / name
        if os.path.lexists(link) and target(link) == value:
            continue
        # No concurrent managed operation: the caller holds the POSIX lock.
        tmp = directory / (".new-" + name + "-" + str(os.getpid()))
        tmp.symlink_to(value)
        try:
            os.replace(tmp, link)
        finally:
            if tmp.is_symlink():
                tmp.unlink()


def archive_paths(stream):
    """Read only tar metadata; never extract archive members."""
    paths = set()
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for member in archive:
            name = member.name.lstrip("/")
            if name.startswith("./"):
                name = name[2:]
            parts = name.split("/")
            if len(parts) < 3 or parts[:2] != ["nix", "store"] or ".." in parts:
                raise ValueError("Unexpected bootstrap archive member: " + name)
            value = "/nix/store/" + parts[2]
            if not STORE.fullmatch(value):
                raise ValueError("Invalid bootstrap archive path: " + value)
            paths.add(value)
    if not paths:
        raise ValueError("Empty bootstrap archive")
    return paths


def bootstrap_paths(runtime, launcher):
    # v012 ships a zstd-compressed tar in its self-extracting ZIP.
    # Use its own unpacking tools, but stream the tar without extracting.
    with zipfile.ZipFile(launcher) as archive:
        members = [name for name in archive.namelist()
                   if re.fullmatch(r"nix/store/[0-9a-z]{32}-nix-portable-store-tarball/tar", name)]
    if len(members) != 1:
        raise ValueError("Expected one pinned bootstrap tar archive")
    unzip = runtime / "busybox/bin/unzip"
    zstd = runtime / "bin/zstd"
    with subprocess.Popen([str(unzip), "-p", launcher, members[0]], stdout=subprocess.PIPE) as source:
        with subprocess.Popen([str(zstd), "-d", "-c"], stdin=source.stdout,
                              stdout=subprocess.PIPE) as decoded:
            source.stdout.close()
            try:
                paths = archive_paths(decoded.stdout)
                # Consume tar padding and check both subprocess exit statuses.
                while decoded.stdout.read(65536):
                    pass
            except BaseException:
                decoded.kill()
                source.kill()
                raise
            if decoded.wait() != 0 or source.wait() != 0:
                raise ValueError("Cannot read complete bootstrap archive")
    return paths


def physical_paths(runtime):
    return {"/nix/store/" + p.name for p in (runtime / "nix/store").iterdir()
            if STORE.fullmatch("/nix/store/" + p.name)}


def parse_paths(output):
    paths = set(output.splitlines())
    if any(not STORE.fullmatch(path) for path in paths):
        raise ValueError("Unexpected Nix store path output")
    return paths


def require_present(runtime, paths):
    missing = paths - physical_paths(runtime)
    if missing:
        raise ValueError("Missing protected store path: " + sorted(missing)[0])


def collect(state, runtime, mode, nix_store, measure, inventory, bootstrap):
    keep, obsolete, roots = plan(state, runtime)
    archive = bootstrap()
    if not archive or not all(STORE.fullmatch(p) for p in archive):
        raise ValueError("Invalid bootstrap archive inventory")
    bootstrap_roots = {value for name, value in roots.items() if name.startswith("bootstrap-")}
    # The pinned launcher must account for the bundled Nix and channel.
    # Extra installed CA bundles are protected as well.
    if not {roots["bootstrap-nix"], roots["bootstrap-channel"]} <= archive:
        raise ValueError("Bootstrap archive does not contain expected runtime paths")
    require_present(runtime, archive | bootstrap_roots)
    print("Retained generation links:", flush=True)
    for name, value in sorted(keep.items()):
        print("  " + name + " -> " + value, flush=True)
    print("Obsolete generation links:", flush=True)
    for link, value in obsolete.items():
        print("  " + link.name + " -> " + value, flush=True)
    print("Protected store paths:", flush=True)
    for name, value in sorted(roots.items()):
        print("  " + name + " -> " + value, flush=True)
    print("Protected bundled archive paths: " + str(len(archive)), flush=True)
    if mode == "--dry-run":
        print("Preview only: no roots removed, no Nix GC invoked; reclaimed size unknown.", flush=True)
        return

    before = measure()
    registered = parse_paths(inventory())
    present = physical_paths(runtime)
    unregistered = present - registered
    generations = {value for name, value in roots.items() if name in ("current", "previous")}
    if not generations <= registered:
        raise ValueError("Current or previous generation is not registered")
    # Unregistered archive entries cannot be Nix roots. Protect registered
    # archive members and their closure; never pass unregistered entries to delete.
    registered_roots = {name: value for name, value in roots.items() if value in registered}
    for value in sorted(archive & registered):
        name = "bootstrap-member-" + hashlib.sha256(value.encode()).hexdigest()
        registered_roots[name] = value
    protected = set(registered_roots.values())
    closure = parse_paths(nix_store(["--query", "--requisites"] + sorted(protected), capture=True))
    if not protected <= closure or not closure <= registered:
        raise ValueError("Incomplete registered protection closure")
    require_present(runtime, closure | archive | bootstrap_roots)
    install_roots(runtime, registered_roots)
    root_lines = set(nix_store(["--gc", "--print-roots"], capture=True).splitlines())
    for name, value in registered_roots.items():
        if ROOT_BASE + "/" + name + " -> " + value not in root_lines:
            raise ValueError("Nix did not recognise protected root: " + name)
    print("Registered paths: " + str(len(registered)), flush=True)
    print("Unregistered store entries preserved: " + str(len(unregistered)), flush=True)

    # Only unlink known, unchanged historical generation links.
    for link, value in obsolete.items():
        if target(link) != value:
            raise ValueError("Generation changed during maintenance: " + str(link))
    for link in obsolete:
        link.unlink()
    # Nix 2.20.6 --print-dead also enumerates unregistered store entries.
    # Intersect with the registered inventory; never invoke unrestricted GC.
    dead = parse_paths(nix_store(["--gc", "--print-dead"], capture=True))
    if dead & closure:
        raise ValueError("Nix reports a protected registered path as dead")
    candidates = sorted(dead & registered & present - archive - bootstrap_roots - closure)
    print("Registered dead paths eligible for deletion: " + str(len(candidates)), flush=True)
    if candidates:
        # One invocation allows Nix to order dependent dead paths correctly.
        # Bound argument size; do not silently split dependency groups.
        if sum(len(os.fsencode(p)) + 1 for p in candidates) > 262144:
            raise ValueError("Deletion set exceeds conservative argument budget")
        nix_store(["--delete"] + candidates)
    # Check physical preservation before another launcher invocation can
    # re-extract missing bundled files and mask an accidental deletion.
    require_present(runtime, unregistered | archive | bootstrap_roots | closure)
    remaining = parse_paths(inventory())
    if not closure <= remaining:
        raise ValueError("Protected registered paths missing after collection")
    if set(candidates) & remaining:
        raise ValueError("Some selected paths remain registered after deletion")
    verified = parse_paths(nix_store(["--query", "--requisites"] + sorted(protected), capture=True))
    if verified != closure:
        raise ValueError("Protected closure changed during collection")
    plan(state, runtime)
    after = measure()
    print("Runtime allocated bytes before: " + str(before), flush=True)
    print("Runtime allocated bytes after:  " + str(after), flush=True)
    print("Net runtime bytes reclaimed:   " + str(before - after), flush=True)


def main():
    mode, state, runtime, launcher = sys.argv[1:]
    if mode not in ("--dry-run", "--apply"):
        raise ValueError("Unknown GC mode")
    def run_nix(binary, args, capture=False):
        command = [launcher, binary, "--store", "local",
                   "--option", "use-sqlite-wal", "false",
                   "--option", "fsync-metadata", "true",
                   "--option", "sandbox", "true",
                   "--option", "min-free", "0", "--option", "max-free", "0"] + args
        if capture:
            return subprocess.check_output(command, text=True)
        subprocess.run(command, check=True)
    def nix_store(args, capture=False):
        return run_nix("nix-store", args, capture)
    def inventory():
        return run_nix("nix", ["path-info", "--all"], capture=True)
    def measure():
        return int(subprocess.check_output(["du", "-s", "-B1", runtime], text=True).split()[0])
    collect(Path(state), Path(runtime), mode, nix_store, measure, inventory,
            lambda: bootstrap_paths(Path(runtime), launcher))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, tarfile.TarError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit("HPC GC stopped: " + str(exc))
