{ pkgs, ... }:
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
}
