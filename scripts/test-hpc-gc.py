"""Offline retention and fail-closed GC tests (no Nix executable)."""
import io
from pathlib import Path
import tarfile
import runpy
import tempfile

gc = runpy.run_path(str(Path(__file__).with_name("hpc-gc.py")))
collect = gc["collect"]
plan = gc["plan"]

# Test streaming tar metadata, including nested entries, without extraction.
stream = io.BytesIO()
with tarfile.open(fileobj=stream, mode="w") as archive:
    for name in ("nix/store/" + "a" * 32 + "-bootstrap",
                 "nix/store/" + "a" * 32 + "-bootstrap/bin/nix",
                 "nix/store/" + "b" * 32 + "-source"):
        archive.addfile(tarfile.TarInfo(name))
stream.seek(0)
assert gc["archive_paths"](stream) == {"/nix/store/" + "a" * 32 + "-bootstrap",
                                       "/nix/store/" + "b" * 32 + "-source"}

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    state = base / "state"
    state.mkdir()
    runtime = base / "runtime"
    physical = runtime / "nix/store"
    physical.mkdir(parents=True)
    (runtime / "channels").mkdir()
    (runtime / "nix/var/nix/gcroots").mkdir(parents=True)

    def store(char, name):
        path = physical / (char * 32 + "-" + name)
        path.mkdir()
        return path, "/nix/store/" + path.name

    _, current = store("a", "home-manager-generation")
    _, previous = store("b", "home-manager-generation")
    _, old = store("c", "home-manager-generation")
    nix, _ = store("d", "nix-2.20.6")
    (nix / "bin").mkdir()
    for cmd in ("nix", "nix-build", "nix-env", "nix-store"):
        p = nix / "bin" / cmd
        p.touch()
        p.chmod(0o700)
    _, channel = store("e", "source")
    cert, _ = store("f", "nss-cacert-3.99")
    bundle = cert / "etc/ssl/certs/ca-bundle.crt"
    bundle.parent.mkdir(parents=True)
    bundle.write_text("test certificate bundle")
    (physical / ("g" * 32 + "-cacert-blocklist.txt.drv")).touch()
    (physical / ("h" * 32 + "-nss-cacert-3.99.drv")).touch()
    (physical / ("i" * 32 + "-cacert-blocklist.txt")).touch()
    store("j", "cacert-build-input")
    (runtime / "channels/nixpkgs").symlink_to(channel)
    for name, value in (("generation-1-1", current), ("generation-2-2", previous),
                        ("generation-3-3", old), ("generation-4-4", current)):
        (state / name).symlink_to(value)
    (state / "current").symlink_to(state / "generation-1-1")
    (state / "previous").symlink_to(state / "generation-2-2")
    keep, obsolete, roots = plan(state, runtime)
    assert len(keep) == 2 and len(obsolete) == 2 and len(roots) == 5
    assert roots["bootstrap-cert-" + cert.name] == "/nix/store/" + cert.name
    bundle.unlink()
    try:
        plan(state, runtime)
    except ValueError as exc:
        assert "CA certificate package" in str(exc)
    else:
        raise AssertionError("Missing certificate bundle accepted")
    bundle.write_text("test certificate bundle")

    _, bootstrap_dep = store("k", "bootstrap-dependency")
    _, unregistered_dep = store("l", "unregistered-bootstrap-dependency")
    _, dead = store("m", "dead-output")
    _, live = store("n", "live-output")
    _, unrelated = store("o", "unregistered-other")
    bootstrap = {value for key, value in roots.items() if key.startswith("bootstrap-")}
    bootstrap.update((bootstrap_dep, unregistered_dep))
    registered = {current, previous, old, bootstrap_dep, dead, live}
    protected = {current, previous, bootstrap_dep}
    def manifest():
        return bootstrap
    def inventory():
        return "\n".join(sorted(registered))
    def forbidden(*args, **kwargs):
        raise AssertionError("Dry run invoked Nix or measurement")
    collect(state, runtime, "--dry-run", forbidden, forbidden, forbidden, manifest)
    assert all(p.is_symlink() for p in obsolete)
    assert not (runtime / "nix/var/nix/gcroots/bmrc-hpc").exists()

    def missing_roots(args, capture=False):
        if args[:2] == ["--query", "--requisites"]:
            return "\n".join(sorted(protected))
        assert args == ["--gc", "--print-roots"]
        return ""
    try:
        collect(state, runtime, "--apply", missing_roots, lambda: 100, inventory, manifest)
    except ValueError as exc:
        assert "recognise protected root" in str(exc)
    else:
        raise AssertionError("Unrecognised GC roots accepted")
    assert all(p.is_symlink() for p in obsolete)

    calls = []
    def fake_nix(args, capture=False):
        calls.append(args)
        if args[:2] == ["--query", "--requisites"]:
            assert set(args[2:]) == protected
            return "\n".join(sorted(protected))
        if args == ["--gc", "--print-roots"]:
            directory = runtime / "nix/var/nix/gcroots/bmrc-hpc"
            return "\n".join(gc["ROOT_BASE"] + "/" + p.name + " -> " + str(p.readlink())
                             for p in directory.iterdir())
        if args == ["--gc", "--print-dead"]:
            # Nix reports unregistered paths as dead as well.
            return "\n".join(sorted({old, dead, unrelated, unregistered_dep} | (bootstrap - registered)))
        if args[0] == "--delete":
            assert set(args[1:]) == {old, dead}
            assert all(not p.is_symlink() for p in obsolete)
            assert all((state / k).is_symlink() for k in keep)
            registered.difference_update(args[1:])
            for value in args[1:]:
                (physical / Path(value).name).rmdir()
            return ""
        raise AssertionError("Unexpected Nix command: " + repr(args))
    sizes = iter([100, 50])
    collect(state, runtime, "--apply", fake_nix, lambda: next(sizes), inventory, manifest)
    assert calls[3][0] == "--delete" and len(calls) == 5
    assert all((state / k).is_symlink() for k in keep)
    assert all((physical / Path(p).name).exists() for p in bootstrap | {unrelated, live})
    # Repeat collection with no eligible paths. No delete command is needed.
    calls.clear()
    sizes = iter([50, 50])
    collect(state, runtime, "--apply", fake_nix, lambda: next(sizes), inventory, manifest)
    assert not any(args[0] == "--delete" for args in calls)
    (state / "previous").unlink()
    (state / "previous").symlink_to("/tmp/generation-1-1")
    try:
        plan(state, runtime)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid pointer accepted")
