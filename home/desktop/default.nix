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
    ./theme.nix
    ./vicinae.nix
    ./klipper-auto-paste.nix
    ./yogurt-hybrid-audio.nix
    ./appearance.nix
    ./krunner.nix
    ./kde-theme.nix
    ./extensions.nix
    ./startup.nix
    ./tools.nix
    ./alacritty.nix
    ./panels.nix
    ./kwin/keybindings.nix
    ./kwin/desktop-auto-back-and-forth.nix
    ./kwin/rounded-corners.nix
    ./kwin/workspaces.nix
    ./kwin/move-follow.nix
  ];
  home.packages = [
    pkgs.noto-fonts
    pkgs.nerd-fonts.fira-code
    pkgs.nerd-fonts.symbols-only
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
        FocusPolicy = "FocusFollowsMouse";
        DelayFocusInterval = 0;
        AutoRaise = false;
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
        # effect draws the Catppuccin outlines independently of decorations.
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
      {
        description = "rbw pinentry dialog";
        match.window-class = {
          value = "pinentry";
          type = "substring";
          match-whole = false;
        };
        apply = {
          # The rbw prompt must be visible above Vicinae while it waits for
          # the master password. Limit the rule to pinentry windows.
          above = {
            value = true;
            apply = "force";
          };
          acceptfocus = {
            value = true;
            apply = "force";
          };
          # A password prompt launched by an explicit user action is allowed
          # to take focus rather than being suppressed as a background window.
          fsplevel = {
            value = 0;
            apply = "force";
          };
        };
      }
      {
        description = "Krohnkite: force minimum size for normal windows";
        match = {
          # Omitting window-class leaves KWin's class match set to
          # Unimportant, applying this workaround to every normal window.
          window-types = [ "normal" ];
        };
        apply.minsize = {
          # QSize is serialized in KConfig as width,height.
          value = "1,1";
          apply = "force";
        };
      }
    ];
  };
}
