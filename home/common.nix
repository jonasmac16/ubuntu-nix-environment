{ ... }:
{
  imports = [
    ./plasma.nix
    ./research.nix
  ];
  home.username = "jonas";
  home.homeDirectory = "/home/jonas";
  home.stateVersion = "25.11";
  # Replace Ubuntu's skeleton Bash startup files without Home Manager
  # backups: differing existing contents and foreign symlinks at these
  # paths are permanently lost on activation. A real directory at one of
  # these paths still aborts activation and needs manual resolution; the
  # forced paths are prefix-matched by Home Manager.
  home.file = {
    ".bashrc".force = true;
    ".profile".force = true;
    ".bash_profile".force = true;
  };
  programs.home-manager.enable = true;
  programs.bash.enable = true;
  targets.genericLinux.enable = true;
  fonts.fontconfig.enable = true;
  xdg.enable = true;
}
