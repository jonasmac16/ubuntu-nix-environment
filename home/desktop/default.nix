{
  lib,
  pkgs,
  ...
}:
{
  # Independent user applications, plus the Nix-managed extension package
  # installed automatically by plasma-manager's panel module (Panel Colorizer
  # — see the extension comment above). Konsole, Kate, Dolphin, Spectacle
  # and the whole Plasma workspace are Kubuntu packages; the Nix profile
  # deliberately contains no KDE application, portal or session binaries.
  imports = [
    ./appearance.nix
    ./extensions.nix
    ./startup.nix
    ./tools.nix
    ./panels.nix
    ./kwin/keybindings.nix
    ./kwin/rounded-corners.nix
    ./kwin/workspaces.nix
    ./kwin/move-follow.nix
  ];
  xdg.mimeApps = {
    enable = true;
    defaultApplications = {
      "x-scheme-handler/terminal" = [ "Alacritty.desktop" ];
      "application/x-terminal-emulator" = [ "Alacritty.desktop" ];
    };
  };

  home.packages = [
    pkgs.noto-fonts
  ];

  # Kubuntu provides Mesa and the display stack. Disable Home Manager's
  # non-NixOS GPU integration, whose setup package would otherwise advertise
  # a /run/opengl-driver link built from Nix and warn on every activation;
  # injecting Nix GL drivers into the distro session is out of scope.
  targets.genericLinux.gpu.enable = false;

  programs.plasma = {
    enable = true;
    overrideConfig = false;
    session.sessionRestore.restoreOpenApplicationsOnLogin = "startWithEmptySession";
    kwin.effects.wobblyWindows.enable = false;
    configFile = {
      "plasmanotifyrc".Notifications.PopupPosition = "TopCenter";
      "kwinrc".Plugins = {
        krohnkiteEnabled = true;
      };
      "kwinrc".ElectricBorders = lib.genAttrs [
        "Bottom"
        "BottomLeft"
        "BottomRight"
        "Left"
        "Right"
        "Top"
        "TopLeft"
        "TopRight"
      ] (_: "None");
      # Edge-triggered effects have separate KWin bindings from the
      # physical border actions above. Empty IntLists mean ElectricNone.
      "kwinrc".TouchEdges = lib.genAttrs [
        "Bottom"
        "Left"
        "Right"
        "Top"
      ] (_: "None");
      "kwinrc"."Effect-overview" = {
        # KConfig IntList values are cleared with an empty scalar, not a Nix list.
        BorderActivate = "";
        GridBorderActivate = "";
      };
      "kwinrc"."Effect-windowview" = {
        BorderActivate = "";
        BorderActivateAll = "";
        BorderActivateClass = "";
      };
      "kwinrc".TabBox = {
        BorderActivate = "";
        BorderAlternativeActivate = "";
      };
      "kwinrc".Windows = {
        SeparateScreenFocus = true;
        ActiveMouseScreen = false;
        ElectricBorders = 0;
        ElectricBorderMaximize = false;
        ElectricBorderTiling = false;
      };
      "kwinrc"."Script-krohnkite" = {
        floatingClass = "wofi";
        # Hyprland-style gaps within the usable screen area.
        screenGapBetween = 5;
        screenGapTop = 10;
        screenGapBottom = 10;
        screenGapLeft = 10;
        screenGapRight = 10;
        maximizeSoleTile = false;
        # Suppress native titlebar decorations on tiles; the Rounded Corners
        # effect draws the Dracula outlines independently of decorations.
        noTileBorder = true;
      };
    };
    window-rules = [
      {
        description = "Wofi launcher";
        match = {
          window-class = {
            value = "wofi";
            type = "substring";
          };
        };
        apply = {
          placement = {
            # KWin 6.6 PlacementCentered (src/options.h: PlacementNone=0,
            # PlacementDefault, PlacementUnknown, PlacementRandom,
            # PlacementSmart, PlacementCentered=5), also unchanged in 6.8.
            value = 5;
            apply = "force";
          };
          above = {
            value = true;
            apply = "force";
          };
          noborder = {
            value = true;
            apply = "force";
          };
        };
      }
    ];
  };
}
