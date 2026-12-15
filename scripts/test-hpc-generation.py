"""A no-op update must not discard the distinct rollback generation."""
from pathlib import Path
import subprocess
import tempfile

helper = Path(__file__).with_name("hpc-generation")
with tempfile.TemporaryDirectory() as tmp:
    state = Path(tmp)
    old, new, duplicate = (state / name for name in ("generation-1-1", "generation-2-2", "generation-3-3"))
    old.symlink_to("/nix/store/old")
    new.symlink_to("/nix/store/new")
    duplicate.symlink_to("/nix/store/new")
    def register(path, root):
        subprocess.run(["bash", "-eu", "-c", 'source "$1"; register_generation "$2" "$3" "$4"',
                        "bash", str(helper), tmp, str(path), root], check=True)
    register(old, "/nix/store/old")
    register(new, "/nix/store/new")
    assert (state / "current").readlink() == new
    assert (state / "previous").readlink() == old
    register(duplicate, "/nix/store/new")
    assert (state / "current").readlink() == new
    assert (state / "previous").readlink() == old
