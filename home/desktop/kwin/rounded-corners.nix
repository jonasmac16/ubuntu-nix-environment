{
  config,
  lib,
  ...
}:
let
  palette = (import ../catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
  hexDigits = {
    "0" = 0;
    "1" = 1;
    "2" = 2;
    "3" = 3;
    "4" = 4;
    "5" = 5;
    "6" = 6;
    "7" = 7;
    "8" = 8;
    "9" = 9;
    a = 10;
    b = 11;
    c = 12;
    d = 13;
    e = 14;
    f = 15;
  };
  hexByte =
    pair: 16 * hexDigits.${builtins.substring 0 1 pair} + hexDigits.${builtins.substring 1 1 pair};
  rgb =
    color:
    let
      hex = lib.removePrefix "#" color;
    in
    lib.concatStringsSep "," (
      map (offset: toString (hexByte (builtins.substring offset 2 hex))) [
        0
        2
        4
      ]
    );
in
{
  programs.plasma.startup.startupScript.restore-rounded-corners = {
    priority = 8;
    runAlways = true;
    text = builtins.readFile ./restore-rounded-corners.sh;
  };

  programs.plasma.configFile."kwinrc" = {
    Plugins.kwin4_effect_shapecornersEnabled = true;
    "Round-Corners" = {
      Size = 10;
      InactiveCornerRadius = 10;
      UseSquircleShape = false;
      OutlineThickness = 2;
      InactiveOutlineThickness = 2;
      OutlineColor = "250,179,135";
      InactiveOutlineColor = rgb palette.surface2;
      ActiveOutlineUseCustom = true;
      InactiveOutlineUseCustom = true;
      ActiveOutlineUsePalette = false;
      InactiveOutlineUsePalette = false;
      ActiveOutlineAlpha = 255;
      InactiveOutlineAlpha = 255;
      OutlineIsGradient = false;
      InactiveOutlineIsGradient = false;
      SecondOutlineThickness = 0;
      InactiveSecondOutlineThickness = 0;
      OuterOutlineThickness = 0;
      InactiveOuterOutlineThickness = 0;
      IncludeNormalWindows = true;
      IncludeDialogs = true;
      DisableRoundTile = false;
      DisableOutlineTile = false;
      DisableRoundMaximize = true;
      DisableOutlineMaximize = true;
      DisableRoundFullScreen = true;
      DisableOutlineFullScreen = true;
    };
  };
}
