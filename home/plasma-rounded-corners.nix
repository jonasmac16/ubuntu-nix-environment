{ ... }:
{
  # The native effect is installed by Ansible against distro KWin.
  programs.plasma.configFile."kwinrc" = {
    Plugins.kwin4_effect_shapecornersEnabled = true;
    "Round-Corners" = {
      Size = 10;
      InactiveCornerRadius = 10;
      UseSquircleShape = false;
      OutlineThickness = 2;
      InactiveOutlineThickness = 1;
      # KConfig QColor uses comma-separated RGB values (Dracula).
      OutlineColor = "189,147,249";
      InactiveOutlineColor = "98,114,164";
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
      DisableRoundTile = false;
      DisableOutlineTile = false;
      DisableRoundMaximize = true;
      DisableOutlineMaximize = true;
      DisableRoundFullScreen = true;
      DisableOutlineFullScreen = true;
    };
  };
}
