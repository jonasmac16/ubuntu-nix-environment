import pathlib
import subprocess
import tempfile

helper = pathlib.Path(__file__).with_name("hpc-nix-bin")
with tempfile.TemporaryDirectory() as tmp:
    store = pathlib.Path(tmp)
    cmd = ["bash", "-c", 'source "$1"; find_nix_bin "$2" 2.20.6', "bash", str(helper), tmp]
    assert subprocess.run(cmd).returncode != 0
    for name in ("a", "b"):
        folder = store / (name + "-nix-2.20.6") / "bin"
        folder.mkdir(parents=True)
        for exe in ("nix", "nix-build", "nix-env", "nix-store"):
            p = folder / exe
            p.touch()
            p.chmod(0o700)
        if name == "a":
            assert subprocess.check_output(cmd, text=True).strip() == str(folder)
    assert subprocess.run(cmd).returncode != 0
