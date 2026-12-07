{ ... }:
{
  # Reconcile the effect after the global theme and desktop scripts run.
  # Use distro KWin over D-Bus, never a Nix-built native plugin.
  programs.plasma.startup.startupScript.restore-rounded-corners = {
    priority = 8;
    runAlways = true;
    text = builtins.readFile ./restore-rounded-corners.sh;
  };

  # The native effect is installed by Ansible against distro KWin.
  programs.plasma.configFile."kwinrc" = {
    Plugins.kwin4_effect_shapecornersEnabled = true;
    "Round-Corners" = {
      Size = 10;
      InactiveCornerRadius = 10;
      UseSquircleShape = false;
      OutlineThickness = 2;
      InactiveOutlineThickness = 2;
      # KConfig QColor uses comma-separated RGB values (Dracula).
      OutlineColor = "255,184,108"; # Dracula orange
      InactiveOutlineColor = "98,114,164"; # Dracula comment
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
