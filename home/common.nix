{ ... }:
{
  imports = [
    ./plasma.nix
    ./research.nix
  ];
  home.username = "jonas";
  home.homeDirectory = "/home/jonas";
  home.stateVersion = "25.11";
  programs.home-manager.enable = true;
  programs.bash.enable = true;
  targets.genericLinux.enable = true;
  fonts.fontconfig.enable = true;
  xdg.enable = true;
}
