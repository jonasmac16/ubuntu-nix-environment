"""Regression checks for LibreOffice packages and Catppuccin integration."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

repo = Path(__file__).resolve().parent.parent
module = (repo / "home/applications/libreoffice.nix").read_text()
applications = (repo / "home/applications/default.nix").read_text()
desktop = (repo / "home/desktop/default.nix").read_text()
plan = (repo / "PLAN.md").read_text()
docs = (repo / "docs/application-modules.md").read_text()
theme_root = repo / "home/applications/libreoffice-theme"
theme_script = repo / "scripts/apply-libreoffice-theme.py"

assert "programs.libreoffice = {" in module
assert "enable = true;" in module
assert "package = pkgs.libreoffice-qt;" in module
assert "./libreoffice.nix" in applications
assert "hunspellDicts.de_DE" in module
assert "hunspellDicts.en_GB-ize" in module
assert "hunspellDicts.en_GB-ise" not in module

# WritingTool is pinned and staged for user-scoped extension installation.
assert 'name = "WritingTool-26.10.oxt";' in module
assert "https://writingtool.org/writingtool/releases/WritingTool-26.10.oxt" in module
assert "22002f803654856f78e16e72b18905e32f92184d83db3a08f7557b496de29eae" in module
assert '".local/share/writingtool/WritingTool-26.10.oxt".source = writingToolOxt;' in module

# Verify the four Peach-accent upstream palettes and application-colour fragments.
for flavour in ("latte", "frappe", "macchiato", "mocha"):
    soc = theme_root / flavour / f"catppuccin-{flavour}-peach.soc"
    xcu = theme_root / flavour / f"catppuccin-{flavour}-peach.xcu"
    assert soc.is_file(), soc
    assert xcu.is_file(), xcu
    assert ET.fromstring(soc.read_bytes()).tag.endswith("color-table")
    ET.fromstring(
        b'<oor:items xmlns:oor="http://openoffice.org/2001/registry">'
        + xcu.read_bytes()
        + b"</oor:items>"
    )
    assert f"Catppuccin {flavour} - peach" in xcu.read_text()
    assert f"./libreoffice-theme/{flavour}/catppuccin-{flavour}-peach.soc" in module
    assert f"./libreoffice-theme/{flavour}/catppuccin-{flavour}-peach.xcu" in module

# Home Manager stages assets and a helper; it does not mutate the live profile.
module_code = "\n".join(line.split("#", 1)[0] for line in module.splitlines())
assert "home.activation" not in module_code
assert "registrymodifications.xcu" not in module_code
assert "programs.libreoffice.settings" not in module_code
assert "catppuccin-libreoffice/apply-theme.py" in module
assert theme_script.is_file()

# Exercise the manual helper on a temporary profile: preserve data, back up and be idempotent.
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    assets = root / "assets"
    user_dir = root / "profile"
    assets.mkdir()
    user_dir.mkdir()
    for suffix in ("soc", "xcu"):
        shutil.copy2(
            theme_root / "mocha" / f"catppuccin-mocha-peach.{suffix}",
            assets / f"catppuccin-mocha-peach.{suffix}",
        )
    registry = user_dir / "registrymodifications.xcu"
    original = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<oor:items xmlns:oor="http://openoffice.org/2001/registry">'
        '<item oor:path="/example"><node oor:name="KeepThisSetting"/></item>'
        '</oor:items>\n'
    ).encode()
    registry.write_bytes(original)
    command = [
        sys.executable,
        str(theme_script),
        "--profile-dir",
        str(user_dir),
        "--assets-dir",
        str(assets),
    ]
    subprocess.run(command, check=True, capture_output=True, text=True)
    updated = registry.read_bytes()
    assert updated.startswith(original.split(b"</oor:items>")[0])
    parsed = ET.fromstring(updated)
    oor = "{http://openoffice.org/2001/registry}"
    assert any(
        node.get(f"{oor}name") == "KeepThisSetting"
        for item in parsed.findall("item")
        for node in item.findall("node")
    )
    assert any(
        node.get(f"{oor}name") == "Catppuccin mocha - peach"
        for item in parsed.findall("item")
        for node in item.findall("node")
    )
    installed_palette = user_dir / "config" / "catppuccin-mocha-peach.soc"
    assert installed_palette.read_bytes() == (assets / installed_palette.name).read_bytes()
    backups = list(user_dir.glob("registrymodifications.xcu.*.bak"))
    assert len(backups) == 1 and backups[0].read_bytes() == original
    subprocess.run(command, check=True, capture_output=True, text=True)
    assert registry.read_bytes() == updated
    assert len(list(user_dir.glob("registrymodifications.xcu.*.bak"))) == 1

# Kubuntu continues to own the desktop graphics stack; no NixGL is introduced.
assert "targets.genericLinux.gpu.enable = false;" in desktop
assert "nixGL" not in module and "nixgl" not in module.lower()
workspace = (repo / "home/desktop/kwin/workspace-applications.nix").read_text()
for app_id in ("libreoffice-writer", "libreoffice-calc", "libreoffice-impress"):
    assert app_id in workspace

assert "Catppuccin LibreOffice" in docs
assert "ffcbb74525eb2837b214cd5a3f2570eb7b1f3dc0" in docs
assert "Extension Manager" in docs
assert "offline" in docs.lower()

print("LibreOffice packages, language dictionaries, WritingTool, Catppuccin assets and safe profile merge passed.")
