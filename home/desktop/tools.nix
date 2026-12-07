{
  config,
  lib,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  palette = (import ./catppuccin-palette.nix).${flavor};
  toRgb = color:
    let
      hex = lib.removePrefix "#" color;
      pair = index: builtins.fromJSON "0x${builtins.substring index 2 hex}";
    in
    lib.concatStringsSep "," (map (index: toString (pair index)) [ 0 2 4 ]);
  ansi = [
    palette.surface2
    palette.red
    palette.green
    palette.yellow
    palette.blue
    palette.pink
    palette.teal
    palette.text
  ];
  ansiBright = [
    palette.overlay0
    palette.red
    palette.green
    palette.yellow
    palette.blue
    palette.mauve
    palette.teal
    palette.text
  ];
  colorSections = lib.concatStringsSep "\n" (lib.imap0 (index: normal: ''
    [Color${toString index}]
    Color=${toRgb normal}
    [Color${toString index}Faint]
    Color=${toRgb normal}
    [Color${toString index}Intense]
    Color=${toRgb (builtins.elemAt ansiBright index)}
  '') ansi);
  konsoleScheme = ''
    [General]
    Description=Catppuccin ${lib.toSentenceCase flavor}
    Opacity=1
    Blur=false
    Wallpaper=
    [Background]
    Color=${toRgb palette.base}
    [BackgroundFaint]
    Color=${toRgb palette.base}
    [BackgroundIntense]
    Color=${toRgb palette.base}
    [Foreground]
    Color=${toRgb palette.text}
    ${colorSections}
  '';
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
      term = "/usr/bin/konsole";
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

  programs.konsole = {
    enable = true;
    defaultProfile = "Workstation";
    profiles.Workstation = {
      colorScheme = "Catppuccin-${flavor}";
      font.name = "Noto Sans Mono";
      font.size = 11;
    };
  };

  xdg.dataFile."konsole/Catppuccin-${flavor}.colorscheme".text = konsoleScheme;

  programs.kate = {
    enable = true;
    package = null;
    editor.theme.name = "Catppuccin ${lib.toSentenceCase flavor}";
    editor.font = {
      family = "Noto Sans Mono";
      pointSize = 11;
    };
  };

  xdg.dataFile."org.kde.syntax-highlighting/themes/Catppuccin ${lib.toSentenceCase flavor}.theme".source =
    ./themes/catppuccin-${flavor}.theme;
}
