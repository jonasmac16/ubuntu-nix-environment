{
  config,
  lib,
  pkgs,
  ...
}:
let
  # Explicitly clear shortcuts above the active desktop count when changing
  # profiles; overrideConfig=false otherwise preserves old KConfig entries.
  desktopCount = builtins.length config.programs.plasma.kwin.virtualDesktops.names;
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
    bindings "Switch to Desktop " "Meta"
    // bindings "Window to Desktop " "Meta+Ctrl";
  # The third-party Move-with-Window action is not consistently registered by
  # KWin on startup. Clear its old global-accelerator bindings and use native
  # KWin D-Bus actions via KDE command shortcuts below.
  clearedMoveFollowShortcuts = lib.genAttrs
    (map (n: "Move with Window to Desktop ${toString n}") desktops)
    (_: [ ]);
  moveAndFollowCommands = lib.listToAttrs (map (n: {
    name = "move-and-follow-desktop-${toString n}";
    value = {
      key = "Meta+Shift+${key n}";
      logs.enabled = false;
      # Desktop-entry Exec fields cannot contain shell operators or quoted
      # multi-command strings. Keep the D-Bus sequence in a real executable.
      command = "${pkgs.writeShellScript "move-and-follow-desktop-${toString n}" ''
        set -e
        /usr/bin/qdbus6 org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component.invokeShortcut "Window to Desktop ${toString n}"
        /usr/bin/qdbus6 org.kde.kglobalaccel /component/kwin org.kde.kglobalaccel.Component.invokeShortcut "Switch to Desktop ${toString n}"
      ''}";
    };
  }) (lib.range 1 desktopCount));
in
{
  programs.plasma = {
    hotkeys.commands = moveAndFollowCommands // {
      launch-wofi = {
        key = "Meta+D";
        logs.enabled = false;
        command = "${pkgs.wofi}/bin/wofi --show drun";
      };
      launch-konsole = {
        key = "Meta+Return";
        logs.enabled = false;
        command = "/usr/bin/konsole";
      };
      launch-file-manager = {
        key = "Meta+E";
        logs.enabled = false;
        command = "/usr/bin/dolphin";
      };
      launch-search = {
        key = "Meta+S";
        logs.enabled = false;
        command = "/usr/bin/krunner";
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
      "org.kde.spectacle.desktop" = {
        FullScreenScreenShot = "Meta+Print";
        RectangularRegionScreenShot = [
          "Meta+Shift+Print"
          "Meta+Shift+S"
          "Alt+Shift+S"
        ];
        ActiveWindowScreenShot = "Alt+Print";
      };
      "org.kde.krunner.desktop"._launch = "Alt+F2";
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
