"""Test the strict parser and both machine-readable interfaces without sudo."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parent.parent
loader = repo / "scripts/kubuntu-settings.py"
active = json.loads(subprocess.check_output([sys.executable, str(loader)], text=True))
with tempfile.TemporaryDirectory() as directory:
    fixture = Path(directory) / "settings.yml"
    version = "99.10" if active["kubuntu"]["version"] != "99.10" else "98.04"
    codename = "fixture" if active["kubuntu"]["ubuntu_codename"] != "fixture" else "otherfixture"
    valid = (f'kubuntu:\n  version: "{version}"\n  release_name: "Fixture Release"\n'
             f'  ubuntu_codename: "{codename}"\n  architecture: "amd64"\n')
    fixture.write_text(valid)
    command = [sys.executable, str(loader), "--settings", str(fixture)]
    expected = {"kubuntu": {"version": version, "release_name": "Fixture Release",
                            "ubuntu_codename": codename, "architecture": "amd64"}}
    assert json.loads(subprocess.check_output(command, text=True, cwd=directory)) == expected
    shell = subprocess.check_output(command + ["--format", "shell"], text=True).rstrip("\n").split("\t")
    assert shell[:4] == [version, "Fixture Release", codename, "amd64"]
    assert json.loads(shell[4]) == expected
    for invalid in (
        "", valid + '  version: "98.04"\n', valid.replace('  architecture: "amd64"\n', ""),
        valid.replace('"amd64"', '"arm64"'), valid.replace(f'"{version}"', version),
        valid.replace(f'"{version}"', '"invalid"'), valid.replace(f'"{codename}"', '"../bad"'),
        valid.replace('"Fixture Release"', '""'), valid + '  extra: "x"\n',
        valid.replace("kubuntu:", "kubuntu: &alias"), valid + "---\n",
    ):
        fixture.write_text(invalid)
        result = subprocess.run(command, capture_output=True, text=True)
        assert result.returncode != 0 and not result.stdout, invalid
    fixture.unlink()
    assert subprocess.run(command, capture_output=True).returncode != 0
print("Strict Kubuntu settings validation and JSON/shell fixture interfaces passed.")
