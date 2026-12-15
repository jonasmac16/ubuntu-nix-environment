"""Check marked-block edits, idempotence and native content preservation."""
from pathlib import Path
import runpy
import tempfile

edit = runpy.run_path(str(Path(__file__).with_name("hpc-hook.py")))["edit"]
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    rc = home / ".bashrc"
    rc.write_text("export NATIVE=yes\n")
    backup = home / "backup"
    backup.mkdir()
    edit(rc, home, "enable", backup)
    first = rc.read_bytes()
    assert first.count(b"# BEGIN BMRC HPC") == 1
    assert (backup / "bashrc-before-hook").read_bytes() == b"export NATIVE=yes\n"
    edit(rc, home, "enable", backup)
    assert rc.read_bytes() == first
    other = home / "other"
    other.mkdir()
    edit(rc, home, "disable", other)
    assert rc.read_bytes() == b"export NATIVE=yes\n"
    rc.write_text("# BEGIN BMRC HPC\n")
    try:
        edit(rc, home, "enable", other)
    except ValueError:
        pass
    else:
        raise AssertionError("Malformed markers accepted")
