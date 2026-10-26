{
  config,
  lib,
  pkgs,
  windowTitleSource,
  ...
}:
let
  kde = pkgs.kdePackages;
  wallpaper = pkgs.fetchurl {
    url = "https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg";
    hash = "sha256-WBckmZfFnLGWpKTk3ln9NDVWEB+EQ6/ufWtCS7RU21M=";
  };
  windowTitle = pkgs.stdenvNoCC.mkDerivation {
    pname = "plasma-window-title";
    version = "0.9.0-unstable-${windowTitleSource.shortRev}";
    src = windowTitleSource;
    dontBuild = true;
    installPhase = ''
      mkdir -p $out/share/plasma/plasmoids/org.kde.windowtitle
      cp -r metadata.json contents $out/share/plasma/plasmoids/org.kde.windowtitle/
    '';
  };
  # One Qt/KDE dependency set, including native widget plugins. Never load
  # these plugins into an apt-installed plasmashell.
  desktop = pkgs.buildEnv {
    name = "plasma-desktop-environment";
    paths =
      (with kde; [
        plasma-workspace
        plasma-desktop
        kwin
        kscreen
        kscreenlocker
        kactivitymanagerd
        kglobalacceld
        kded
        kde-cli-tools
        systemsettings
        polkit-kde-agent-1
        powerdevil
        plasma-nm
        plasma-pa
        breeze
        breeze-icons
        qqc2-desktop-style
        qqc2-breeze-style
        plasma-integration
        kde-gtk-config
        qtwayland
        (lib.getBin qttools) # plasma-manager's startup scripts invoke qdbus.
        qtsvg
        kio
        kio-extras
        kio-fuse
        kservice
        kimageformats
        kdeclarative
        kirigami
        kirigami-addons
        kitemmodels
        plasma-activities
        libplasma
        plasma5support
        frameworkintegration
        kiconthemes
        kpackage
        kwallet
        kwalletmanager
        baloo
        milou
        ksystemstats
        konsole
        dolphin
        kate
        spectacle
        plasma-systemmonitor
        xdg-desktop-portal-kde
        krohnkite
      ])
      ++ [
        pkgs.kara
        pkgs.plasma-panel-colorizer
        pkgs.plasmusic-toolbar
        windowTitle
        pkgs.dracula-theme
        pkgs.hicolor-icon-theme
        pkgs.xdg-desktop-portal
      ];
    pathsToLink = [
      "/bin"
      "/lib"
      "/libexec"
      "/share"
      "/etc/xdg"
    ];
    extraOutputsToInstall = [ "out" ];
  };
  session = pkgs.writeShellApplication {
    name = "start-plasma-workstation";
    text = ''
      # SDDM does not run an interactive shell. Set the complete environment
      # before Plasma imports it into D-Bus and the systemd user manager.
      # Home Manager's POSIX session script is not written for nounset shells.
      set +u
      # shellcheck disable=SC1091
      . "${config.home.sessionVariablesPackage}/etc/profile.d/hm-session-vars.sh"
      set -u
      export PATH="${desktop}/bin:${config.home.profileDirectory}/bin:$PATH"
      export XDG_DATA_DIRS="${desktop}/share:$XDG_DATA_DIRS"
      export XDG_CONFIG_DIRS="${desktop}/etc/xdg:''${XDG_CONFIG_DIRS:-/etc/xdg}"
      export QT_PLUGIN_PATH="${desktop}/${kde.qtbase.qtPluginPrefix}"
      export QML2_IMPORT_PATH="${desktop}/${kde.qtbase.qtQmlPrefix}"
      export QML_IMPORT_PATH="$QML2_IMPORT_PATH"
      export XDG_CURRENT_DESKTOP=KDE
      export XDG_SESSION_DESKTOP=KDE
      export XDG_SESSION_TYPE=wayland
      export QT_QPA_PLATFORM=wayland
      export XDG_MENU_PREFIX=plasma-
      export XCURSOR_PATH="${desktop}/share/icons:$HOME/.icons:/usr/share/icons"
      export XKB_CONFIG_ROOT="${pkgs.xkeyboard_config}/share/X11/xkb"
      ${pkgs.dbus}/bin/dbus-update-activation-environment --systemd \
        PATH XDG_DATA_DIRS XDG_CONFIG_DIRS QT_PLUGIN_PATH QML2_IMPORT_PATH QML_IMPORT_PATH \
        XDG_CURRENT_DESKTOP XDG_SESSION_DESKTOP XDG_SESSION_TYPE QT_QPA_PLATFORM \
        XDG_MENU_PREFIX XCURSOR_PATH XKB_CONFIG_ROOT NIX_XDG_DESKTOP_PORTAL_DIR LOCALE_ARCHIVE_2_27
      /usr/bin/systemctl --user daemon-reload
      exec ${desktop}/bin/startplasma-wayland
    '';
  };
in
{
  home.packages = [
    desktop
    session
    pkgs.noto-fonts
  ];
  systemd.user.packages = [ desktop ];
  # D-Bus starts before SDDM's session script; use its standard user search path.
  xdg.dataFile."dbus-1/services" = {
    source = "${desktop}/share/dbus-1/services";
    recursive = true; # Coexist with activation files from other user applications.
  };
  # The pinned plasma-manager generates /bin/sh scripts with Bash-only ERR
  # traps. Ubuntu /bin/sh is Dash. Run each script explicitly with pinned Bash
  # so failed theme/panel applications are retried rather than marked complete.
  xdg.dataFile."plasma-manager/run_all.sh".text = lib.mkForce ''
    #!${pkgs.bash}/bin/bash
    restart_file="${config.xdg.dataHome}/plasma-manager/services_to_restart"
    rm -f "$restart_file"
    for script in "${config.xdg.dataHome}/plasma-manager/${config.programs.plasma.startup.scriptsDir}"/*.sh; do
      if [[ -x "$script" ]]; then
        ${pkgs.bash}/bin/bash "$script"
      fi
    done
    if [[ -f "$restart_file" ]]; then
      while IFS= read -r service; do
        /usr/bin/systemctl --user restart "$service"
      done < <(sort -u "$restart_file")
    fi
  '';
  # System integration consumes this immutable closure, not an unrooted path.
  home.file.".local/share/workstation/gpu-drivers".source = config.targets.genericLinux.gpu.drivers;
  home.file.".local/share/workstation/desktop".source = desktop;

  xdg.portal = {
    enable = true;
    extraPortals = [ kde.xdg-desktop-portal-kde ];
    config.common.default = [ "kde" ];
    config.kde.default = [ "kde" ];
  };

  programs.wofi = {
    enable = true;
    settings = {
      show = "drun";
      normal_window = true;
      allow_images = true;
      insensitive = true;
      width = 640;
      height = 420;
      term = "${kde.konsole}/bin/konsole";
    };
    style = ''
      window { background-color: #282a36; color: #f8f8f2; border: 2px solid #bd93f9; border-radius: 8px; }
      #input { margin: 8px; background-color: #44475a; color: #f8f8f2; }
      #entry { padding: 8px; }
      #entry:selected { background-color: #6272a4; }
      #text:selected { color: #f8f8f2; }
    '';
  };

  programs.konsole = {
    enable = true;
    defaultProfile = "Workstation";
    profiles.Workstation = {
      colorScheme = "Dracula";
      font.name = "Noto Sans Mono";
      font.size = 11;
    };
  };
  xdg.dataFile."konsole/Dracula.colorscheme".source = pkgs.fetchurl {
    url = "https://raw.githubusercontent.com/dracula/konsole/d525667c48b37f76aa28df8968e988ba219d4448/Dracula.colorscheme";
    hash = "sha256-zZM6THm3gq/C6RxB9tQ0IxO1DxFfQbei6vEZboicXos=";
  };
  programs.kate = {
    enable = true;
    editor.theme.name = "Dracula";
    editor.font = {
      family = "Noto Sans Mono";
      pointSize = 11;
    };
  };

  programs.plasma = {
    enable = true;
    overrideConfig = false;
    workspace = {
      wallpaper = wallpaper;
      colorScheme = "Dracula";
      theme = "breeze-dark";
      iconTheme = "breeze-dark";
      cursor.theme = "Breeze_Light";
    };
    hotkeys.commands = {
      launch-wofi = {
        key = "Meta+Space";
        command = "${pkgs.wofi}/bin/wofi --show drun";
      };
      launch-konsole = {
        key = "Meta+Shift+Return";
        command = "${kde.konsole}/bin/konsole";
      };
    };
    shortcuts."org.kde.krunner.desktop"._launch = [ "Alt+F2" ];
    # Preserve Plasma's lock, show-desktop, minimize and tile-editor shortcuts.
    shortcuts.kwin = {
      KrohnkiteFocusRight = "Meta+Alt+L";
      KrohnkiteFocusLeft = "Meta+Alt+H";
      KrohnkiteDecrease = "Meta+Alt+D";
      KrohnkiteTileLayout = "Meta+Alt+T";
      KrohnkiteMonocleLayout = "Meta+Alt+M";
      KrohnkiteRotate = "Meta+Alt+R";
      KrohnkiteRotatePart = "Meta+Alt+Shift+R";
    };
    configFile = {
      "kwinrc".Plugins.krohnkiteEnabled = true;
      "kwinrc"."Script-krohnkite".floatingClass = "wofi";
      "kwinrc".Desktops.Number = 4;
      "kwinrc".Windows.SeparateScreenFocus = true;
      "kwinrc".Windows.ActiveMouseScreen = false;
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
            # KWin 6.8 PlacementCentered (src/options.h).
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
    panels = [
      {
        location = "top";
        height = 36;
        floating = true;
        widgets = [
          "org.kde.plasma.kickoff"
          "org.dhruv8sh.kara"
          "org.kde.windowtitle"
          "org.kde.plasma.panelspacer"
          "plasmusic-toolbar"
          "org.kde.plasma.panelspacer"
          "org.kde.plasma.systemtray"
          "org.kde.plasma.digitalclock"
          {
            name = "luisbocanegra.panel.colorizer";
            config.General = {
              isEnabled = true;
              hideWidget = true;
              # Use the v8 schema, not plasma-manager's older high-level options.
              globalSettings = builtins.toJSON {
                panel.normal = {
                  enabled = true;
                  backgroundColor = {
                    enabled = true;
                    custom = "#282a36";
                    sourceType = 0;
                  };
                };
                widgets.normal = {
                  enabled = true;
                  foregroundColor = {
                    enabled = true;
                    custom = "#f8f8f2";
                    sourceType = 0;
                  };
                };
              };
            };
          }
        ];
      }
    ];
  };
}
