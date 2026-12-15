"""Offline retention and fail-closed GC tests (no Nix executable)."""
from pathlib import Path
import runpy
import tempfile

gc = runpy.run_path(str(Path(__file__).with_name("hpc-gc.py")))
collect = gc["collect"]
plan = gc["plan"]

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

    def forbidden(*args, **kwargs):
        raise AssertionError("Dry run invoked Nix or measurement")
    collect(state, runtime, "--dry-run", forbidden, forbidden)
    assert all(p.is_symlink() for p in obsolete)
    assert not (runtime / "nix/var/nix/gcroots/bmrc-hpc").exists()

    def missing_roots(args, capture=False):
        assert args != ["--gc"]
        return ""
    try:
        collect(state, runtime, "--apply", missing_roots, lambda: 100)
    except ValueError:
        pass
    else:
        raise AssertionError("Unrecognised GC roots accepted")
    assert all(p.is_symlink() for p in obsolete)

    calls = []
    def fake_nix(args, capture=False):
        calls.append(args)
        if args == ["--gc", "--print-roots"]:
            return "\n".join(gc["ROOT_BASE"] + "/" + k + " -> " + v for k, v in roots.items())
        if args == ["--gc"]:
            assert all(not p.is_symlink() for p in obsolete)
            assert all((state / k).is_symlink() for k in keep)
        return ""
    sizes = iter([100, 50])
    collect(state, runtime, "--apply", fake_nix, lambda: next(sizes))
    assert calls[2] == ["--gc"] and len(calls) == 4
    assert all((state / k).is_symlink() for k in keep)
    (state / "previous").unlink()
    (state / "previous").symlink_to("/tmp/generation-1-1")
    try:
        plan(state, runtime)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid pointer accepted")
