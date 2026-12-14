{ pkgs, ... }:
let
  # Fixed upstream release. The supplied SHA-256 is enforced by Nix at fetch
  # time; a mismatch makes the derivation fail rather than accepting changed
  # content from the release server.
  writingToolOxt = pkgs.fetchurl {
    name = "WritingTool-26.10.oxt";
    url = "https://writingtool.org/writingtool/releases/WritingTool-26.10.oxt";
    sha256 = "22002f803654856f78e16e72b18905e32f92184d83db3a08f7557b496de29eae";
  };
in
{
  programs.libreoffice = {
    enable = true;
    # Use the Qt build for the user's Kubuntu Plasma desktop. The desktop
    # runtime itself remains distro-owned; this is an independent application.
    package = pkgs.libreoffice-qt;
  };

  # en_GB-ize installs the locale's standard en_GB dictionary filename.
  # Do not install en_GB-ise alongside it: both packages target the same
  # locale filename and would provide conflicting spelling conventions.
  home.packages = with pkgs; [
    hunspellDicts.de_DE
    hunspellDicts.en_GB-ize
  ];

  # Stage the pinned extension for a deliberate, user-scoped installation
  # through LibreOffice Extension Manager. Do not auto-register it or take
  # ownership of registrymodifications.xcu during Home Manager activation.
  home.file.".local/share/writingtool/WritingTool-26.10.oxt".source = writingToolOxt;
}
