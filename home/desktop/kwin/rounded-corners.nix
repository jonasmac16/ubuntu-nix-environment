{
  config,
  ...
}:
let
  palette = (import ../catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
  rgb =
    color:
    let
      hex = builtins.substring 1 6 color;
      part = index: builtins.fromJSON "0x${builtins.substring index 2 hex}";
    in
    builtins.concatStringsSep "," (
      map (index: toString (part index)) [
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
