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

# Do not force registrymodifications.xcu or take over existing preferences.
assert "settings =" not in module
assert "registrymodifications.xcu" not in module

# Kubuntu remains the owner of the graphics/desktop runtime. The feature
# must not enable generic GPU integration or add an unproven NixGL wrapper.
assert "targets.genericLinux.gpu.enable = false;" in desktop
assert "nixGL" not in module
assert "nixgl" not in module.lower()
assert "programs.libreoffice.settings" not in module

# The grammar extension is gated until its fixed artifact checksum is
# verified; the docs must not claim that grammar support is already installed.
assert "WritingTool 26.10" in plan
assert "SHA-256 has not been independently verified" in plan
assert "not yet packaged" in docs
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

print("LibreOffice shared module, Qt package, German/en_GB-ize dictionaries, user-profile safety and graphics safeguards passed.")
