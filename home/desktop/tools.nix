{
  config,
  lib,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  palette = (import ./catppuccin-palette.nix).${flavor};

in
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
      term = "/usr/bin/alacritty";
    };
    style = ''
      window {
        background-color: ${palette.base};
        color: ${palette.text};
        border: 2px solid ${palette.peach};
        border-radius: 8px;
      }
      #input {
        margin: 8px;
        background-color: ${palette.surface0};
        color: ${palette.text};
        border-radius: 6px;
      }
      #entry { padding: 8px; }
      #entry:selected {
        background-color: ${palette.surface1};
        border-radius: 5px;
      }
      #text:selected { color: ${palette.text}; }
    '';
  };

  programs.plasma.configFile."kdeglobals".General = {
    fixed = "FiraCode Nerd Font Mono,11,-1,5,400,0,0,0,0,0";
    TerminalApplication = "/usr/bin/alacritty";
    TerminalService = "Alacritty.desktop";
  };

  programs.konsole = {
    enable = true;
    defaultProfile = "Workstation";
    profiles.Workstation = {
      colorScheme = "catppuccin-${flavor}";
      font.name = "FiraCode Nerd Font Mono";
      font.size = 11;
    };
  };

  xdg.dataFile."konsole/catppuccin-${flavor}.colorscheme".source =
    ./themes/catppuccin-${flavor}.colorscheme;

  programs.kate = {
    enable = true;
    package = null;
    editor.theme.name = "Catppuccin ${lib.toSentenceCase flavor}";
    editor.font = {
      family = "FiraCode Nerd Font Mono";
      pointSize = 11;
    };
  };

  xdg.dataFile."org.kde.syntax-highlighting/themes/Catppuccin ${lib.toSentenceCase flavor}.theme".source =
    ./themes/catppuccin-${flavor}.theme;
}
