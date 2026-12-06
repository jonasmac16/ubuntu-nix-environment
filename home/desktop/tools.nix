{ pkgs, ... }:
{
  programs.wofi = {
    enable = true;
    settings = {
      show = "drun";
      normal_window = true;
      allow_images = true;
      insensitive = true;
      width = 640;
      height = 420;
      # The distro Konsole is the configured terminal for terminal entries.
      term = "/usr/bin/konsole";
    };
    style = ''
      window { background-color: #282a36; color: #f8f8f2; border: 2px solid #bd93f9; border-radius: 8px; }
      #input { margin: 8px; background-color: #44475a; color: #f8f8f2; }
      #entry { padding: 8px; }
      #entry:selected { background-color: #6272a4; }
      #text:selected { color: #f8f8f2; }
    '';
  };

  programs.konsole = {
    enable = true;
    defaultProfile = "Workstation";
    profiles.Workstation = {
      colorScheme = "Dracula";
      font.name = "Noto Sans Mono";
      font.size = 11;
    };
  };
  programs.kate = {
    enable = true;
    # The pinned plasma-manager kate module installs cfg.package (default
    # pkgs.kdePackages.kate) into home.packages when enabled. Kubuntu owns
    # the Kate binary, so keep only the declarative editor settings.
    package = null;
    editor.theme.name = "Dracula";
    editor.font = {
      family = "Noto Sans Mono";
      pointSize = 11;
    };
  };
}
