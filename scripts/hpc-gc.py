"""Conservative GC for the pinned, unbundled nix-portable v012 runtime."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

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


def collect(state, runtime, mode, nix_store, measure):
    keep, obsolete, roots = plan(state, runtime)
    print("Retained generation links:", flush=True)
    for name, value in sorted(keep.items()):
        print("  " + name + " -> " + value, flush=True)
    print("Obsolete generation links:", flush=True)
    for link, value in obsolete.items():
        print("  " + link.name + " -> " + value, flush=True)
    print("Protected store roots:", flush=True)
    for name, value in sorted(roots.items()):
        print("  " + name + " -> " + value, flush=True)
    if mode == "--dry-run":
        print("Preview only: no roots removed, no Nix GC invoked; reclaimed size unknown.", flush=True)
        return

    before = measure()
    protected = sorted(set(roots.values()))
    # Validate registration and closure before modifying any roots.
    nix_store(["--query", "--requisites"] + protected, capture=True)
    install_roots(runtime, roots)
    registered = set(nix_store(["--gc", "--print-roots"], capture=True).splitlines())
    for name, value in roots.items():
        if ROOT_BASE + "/" + name + " -> " + value not in registered:
            raise ValueError("Nix did not recognise protected root: " + name)
    # Only unlink known, unchanged historical generation links. Nix manages
    # its own indirect roots and preserves all other registered live roots.
    for link, value in obsolete.items():
        if target(link) != value:
            raise ValueError("Generation changed during maintenance: " + str(link))
    for link in obsolete:
        link.unlink()
    nix_store(["--gc"])
    nix_store(["--query", "--requisites"] + protected, capture=True)
    after = measure()
    print("Runtime allocated bytes before: " + str(before), flush=True)
    print("Runtime allocated bytes after:  " + str(after), flush=True)
    print("Net runtime bytes reclaimed:   " + str(before - after), flush=True)


def main():
    mode, state, runtime, launcher = sys.argv[1:]
    if mode not in ("--dry-run", "--apply"):
        raise ValueError("Unknown GC mode")
    def nix_store(args, capture=False):
        command = [launcher, "nix-store", "--store", "local",
                   "--option", "use-sqlite-wal", "false",
                   "--option", "fsync-metadata", "true",
                   "--option", "sandbox", "true"] + args
        if capture:
            return subprocess.check_output(command, text=True)
        subprocess.run(command, check=True)
    def measure():
        return int(subprocess.check_output(["du", "-s", "-B1", runtime], text=True).split()[0])
    collect(Path(state), Path(runtime), mode, nix_store, measure)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit("HPC GC stopped: " + str(exc))
