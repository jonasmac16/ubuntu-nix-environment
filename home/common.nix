{ pkgs, ... }:

{
  home.username = "jonas";
  home.homeDirectory = "/home/jonas";
  home.stateVersion = "25.11";

  home.packages = [ pkgs.foot ];

  programs.home-manager.enable = true;

  wayland.windowManager.sway = {
    enable = true;
    package = pkgs.sway;
    config = {
      modifier = "Mod4";
      terminal = "foot";
      menu = "foot -e sh -c 'command -v fuzzel >/dev/null && fuzzel || exec sh'";
      keybindings = {
        "Mod4+Return" = "exec foot";
        "Mod4+Shift+e" = "exit";
        "Mod4+Shift+c" = "reload";
      };
    };
  };

  home.sessionVariables = {
    XDG_CURRENT_DESKTOP = "sway";
    XDG_SESSION_TYPE = "wayland";
  };
}
