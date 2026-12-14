"""Regression checks for the shared LibreOffice configuration."""

from pathlib import Path

repo = Path(__file__).resolve().parent.parent
module = (repo / "home/applications/libreoffice.nix").read_text()
applications = (repo / "home/applications/default.nix").read_text()
desktop = (repo / "home/desktop/default.nix").read_text()
plan = (repo / "PLAN.md").read_text()
docs = (repo / "docs/application-modules.md").read_text()

# LibreOffice is a shared application and explicitly uses the Qt build.
assert "programs.libreoffice = {" in module
assert "enable = true;" in module
assert "package = pkgs.libreoffice-qt;" in module
assert "./libreoffice.nix" in applications

# Both Hunspell dictionaries are installed, with only the requested en_GB
# spelling convention. Both packages install a dictionary under locale names.
assert "hunspellDicts.de_DE" in module
assert "hunspellDicts.en_GB-ize" in module
assert "hunspellDicts.en_GB-ise" not in module

# Pin the fixed WritingTool release and stage it for user-scoped extension
# installation. Nix fetchurl enforces this digest when the file is fetched.
assert 'name = "WritingTool-26.10.oxt";' in module
assert "https://writingtool.org/writingtool/releases/WritingTool-26.10.oxt" in module
assert "22002f803654856f78e16e72b18905e32f92184d83db3a08f7557b496de29eae" in module
assert 'home.file.".local/share/writingtool/WritingTool-26.10.oxt".source = writingToolOxt;' in module

# Ignore comments when checking for profile-mutating configuration: the
# module intentionally documents that it does not touch this user-owned file.
module_code = "\\n".join(
    line.split("#", 1)[0] for line in module.splitlines()
)
assert "registrymodifications.xcu" not in module_code
assert "home.activation" not in module_code

# Do not force registrymodifications.xcu or take over existing preferences.
assert "settings =" not in module_code

# Kubuntu remains the owner of the graphics/desktop runtime. The feature
# must not enable generic GPU integration or add an unproven NixGL wrapper.
assert "targets.genericLinux.gpu.enable = false;" in desktop
assert "nixGL" not in module
assert "nixgl" not in module.lower()
assert "programs.libreoffice.settings" not in module

# User installs the extension through the supported GUI; grammar operation
# remains a live, offline acceptance test rather than a claim from packaging.
assert "WritingTool 26.10" in plan
assert "22002f803654856f78e16e72b18905e32f92184d83db3a08f7557b496de29eae" in plan
assert "Extension Manager" in docs
assert "offline" in docs.lower()

# Existing workspace rules already cover Writer/Calc/Impress and are not
# duplicated or rewritten here.
workspace = (repo / "home/desktop/kwin/workspace-applications.nix").read_text()
for app_id in [
    "libreoffice-writer",
    "libreoffice-calc",
    "libreoffice-impress",
]:
    assert app_id in workspace

print("LibreOffice, German/en_GB-ize dictionaries, pinned WritingTool staging, profile safety and graphics safeguards passed.")
