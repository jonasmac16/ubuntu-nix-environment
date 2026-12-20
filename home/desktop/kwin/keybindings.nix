{
  config,
  lib,
  ...
}:
let
  # Explicitly clear shortcuts above the active desktop count when changing
  # profiles; overrideConfig=false otherwise preserves old KConfig entries.
  desktopCount = builtins.length config.programs.plasma.kwin.virtualDesktops.names;
  # The extension directory ID is the pinned Nix package name (the HM module
  # links each extension at vicinae/extensions/<package.name>).
  bitwardenExtension = builtins.head config.programs.vicinae.extensions;
  desktops = lib.range 1 10;
  key = n: if n == 10 then "0" else toString n;
  bindings =
    prefix: modifier:
    lib.listToAttrs (
      map (n: {
        name = "${prefix}${toString n}";
        value = if n <= desktopCount then "${modifier}+${key n}" else [ ];
      }) desktops
    );
  desktopShortcuts =
    lib.genAttrs (map (n: "Switch to Desktop ${toString n}") desktops) (_: [ ])
    // bindings "Window to Desktop " "Meta+Ctrl";
  # Clear the retired third-party Move-with-Window actions. The replacement
  # KWin script registers its own action names; configure those separately.
  clearedMoveFollowShortcuts = lib.genAttrs (map (
    n: "Move with Window to Desktop ${toString n}"
  ) desktops) (_: [ ]);
in
{
  programs.plasma = {
    hotkeys.commands = {
      launch-konsole = {
        key = "Meta+Return";
        logs.enabled = false;
        command = "/usr/bin/alacritty";
      };
      launch-file-manager = {
        key = "Meta+E";
        logs.enabled = false;
        command = "/usr/bin/dolphin";
      };
      launch-search = {
        key = "Meta+S";
        logs.enabled = false;
        command = "/usr/bin/krunner --runner baloosearch";
      };
      launch-bitwarden = {
        key = "Meta+G";
        logs.enabled = false;
        command = "${config.home.profileDirectory}/bin/vicinae cmd launch @bl4zee1g:${bitwardenExtension.name}:browse-vault";
      };
      launch-browser = {
        key = "Meta+B";
        logs.enabled = false;
        command = "/usr/bin/xdg-open https://www.google.com/";
      };
      launch-system-settings = {
        key = "Meta+Shift+E";
        logs.enabled = false;
        command = "/usr/bin/systemsettings";
      };
      launch-global-theme = {
        key = "Meta+T";
        logs.enabled = false;
        command = "/usr/bin/systemsettings kcm_lookandfeel";
      };
      launch-display-settings = {
        key = "Meta+Alt+D";
        logs.enabled = false;
        command = "/usr/bin/systemsettings kcm_kscreen";
      };
      launch-shortcut-settings = {
        key = "Meta+Shift+K";
        logs.enabled = false;
        command = "/usr/bin/systemsettings kcm_keys";
      };
    };
    shortcuts = {
      # Plasma Manager creates this command desktop-entry group. Bind the
      # service action explicitly as well as declaring the command's key;
      # KGlobalAccel otherwise may leave the custom action unassigned.
      "services/plasma-manager-commands.desktop".launch-bitwarden = "Meta+G";
      "org.kde.spectacle.desktop" = {
        FullScreenScreenShot = "Meta+Print";
        RectangularRegionScreenShot = [
          "Meta+Shift+Print"
          "Meta+Shift+S"
          "Alt+Shift+S"
        ];
        ActiveWindowScreenShot = "Alt+Print";
      };
      ksmserver."Lock Session" = [
        "Ctrl+Alt+L"
        "Screensaver"
      ];
      kwin = {
        "Window Close" = "Meta+Q";
        "Window Maximize" = "Meta+F";
        "Window Fullscreen" = "Meta+Shift+F";
        "Window Minimize" = "Meta+Shift+M";
        "Show Desktop" = "Meta+Shift+D";
        "Edit Tiles" = "Meta+Ctrl+T";
        "Overview" = "Meta+A";
        "Grid View" = "Meta+Ctrl+Tab";
        "Walk Through Windows" = [
          "Alt+Tab"
          "Meta+Ctrl+S"
        ];
        "Switch to Next Desktop" = [
          "Meta+Tab"
          "Meta+."
        ];
        "Switch to Previous Desktop" = [
          "Meta+Shift+Tab"
          "Meta+,"
        ];
        "Window to Next Desktop" = "Meta+Ctrl+]";
        "Window to Previous Desktop" = "Meta+Ctrl+[";
        KrohnkiteToggleFloat = "Meta+Space";
        KrohnkiteFloatAll = "Meta+Alt+Space";
        KrohnkiteNextLayout = "Meta+Alt+L";
        KrohnkiteBTreeLayout = "Meta+Alt+1";
        KrohnkiteTileLayout = "Meta+Alt+2";
        KrohnkiteColumnsLayout = "Meta+Alt+3";
        KrohnkiteMonocleLayout = "Meta+Alt+4";
        KrohnkiteSpiralLayout = "Meta+Alt+5";
        KrohnkiteQuarterLayout = "Meta+Alt+6";
        KrohnkiteSpreadLayout = "Meta+Alt+7";
        KrohnkiteStairLayout = "Meta+Alt+8";
        KrohnkiteFloatingLayout = "Meta+Alt+9";
        KrohnkiteIncrease = "Meta+I";
        KrohnkiteDecrease = "Meta+Ctrl+D";
        KrohnkiteSetMaster = "Meta+Ctrl+Return";
        KrohnkiteRotate = "Meta+Alt+R";
        KrohnkiteRotatePart = "Meta+Alt+Shift+R";
        KrohnkiteFocusNext = "Meta+J";
        KrohnkiteFocusPrev = "Meta+K";
        KrohnkiteFocusLeft = "Meta+Left";
        KrohnkiteFocusRight = "Meta+Right";
        KrohnkiteFocusUp = "Meta+Up";
        KrohnkiteFocusDown = "Meta+Down";
        KrohnkiteShiftLeft = [
          "Meta+Ctrl+Left"
          "Meta+Alt+Left"
          "Meta+Shift+H"
        ];
        KrohnkiteShiftRight = [
          "Meta+Ctrl+Right"
          "Meta+Alt+Right"
          "Meta+Shift+L"
        ];
        KrohnkiteShiftUp = [
          "Meta+Ctrl+Up"
          "Meta+Alt+Up"
        ];
        KrohnkiteShiftDown = [
          "Meta+Ctrl+Down"
          "Meta+Alt+Down"
          "Meta+Shift+J"
        ];
        KrohnkiteShrinkWidth = "Meta+Shift+Left";
        KrohnkitegrowWidth = "Meta+Shift+Right";
        KrohnkiteShrinkHeight = "Meta+Shift+Up";
        KrohnkiteGrowHeight = "Meta+Shift+Down";
        "Window Quick Tile Left" = [ ];
        "Window Quick Tile Right" = [ ];
        "Window Quick Tile Top" = [ ];
        "Window Quick Tile Bottom" = [ ];
        "Switch Window Left" = [ ];
        "Switch Window Right" = [ ];
        "Switch Window Up" = [ ];
        "Switch Window Down" = [ ];
        "Switch One Desktop to the Left" = [ ];
        "Switch One Desktop to the Right" = [ ];
        "Switch One Desktop Up" = [ ];
        "Switch One Desktop Down" = [ ];
      }
      // desktopShortcuts
      // clearedMoveFollowShortcuts;
    };
    configFile."kwinrc" = {
      MouseBindings = {
        CommandAllKey = "Meta";
        CommandAll1 = "Move";
        CommandAll3 = "Resize";
      };
    };
  };
}
