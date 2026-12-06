{
  config,
  lib,
  pkgs,
  nokaraSource,
  windowTitleSource,
  ...
}:
let
  # 1. Fetch the wallpaper from an online source
  wallpaper = pkgs.fetchurl {
    url = "https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg";
    hash = "sha256-WBckmZfFnLGWpKTk3ln9NDVWEB+EQ6/ufWtCS7RU21M=";
  };

  # 2. Apply a Gaussian blur at build time using ImageMagick
  blurredWallpaper =
    pkgs.runCommand "blurred-lockscreen-wallpaper.png"
      {
        nativeBuildInputs = [ pkgs.imagemagick ];
      }
      ''
        magick "${wallpaper}" -blur 0x20 "$out"
      '';
  # Data-only extension assets. The Kubuntu-owned Plasma, KWin, Qt and KDE
  # frameworks applications are never installed from Nix; each data-only
  # extension below ships portable user data into XDG directories, where
  # the distro shell discovers it:
  #
  #  - Window Title (harunkrl fork, pinned flake input) is pure QML and is
  #    copied without any build step.
  #  - PlasMusic Toolbar's nixpkgs package is a stdenvNoCC data copy of the
  #    pinned upstream v4.3.1 source; only its plasmoid files are linked
  #    here. plasma-manager's automatic home.packages install of the package
  #    is neutralized in the flake overlay.
  #  - Kröhnkite's nixpkgs package builds the pinned Codeberg 0.9.9.2 source
  #    with tsc/kpackagetool6 at build time only; the installed script below
  #    is declarative QML/JavaScript with no native library.
  #  - Nokara (n3thshan fork of the retired Kara applet, pinned flake input)
  #    is pure QML/JavaScript with no native library; only its metadata.json
  #    and contents/ are copied and linked as user data.
  #  - The Dracula KDE color scheme comes from the pinned dracula/gtk source
  #    data in nixpkgs (pure theme files, no binaries).
  #
  # Panel Colorizer is the single deliberate Nix-managed native exception
  # (no Kubuntu package exists upstream, and the repository owner chose the
  # Nix route over dropping the widget): plasma-manager's panel module
  # installs its package into home.packages automatically, so its applet
  # lands in the profile's share directory and distro plasmashell discovers
  # it through the generic Linux XDG_DATA_DIRS integration. The
  # plasma-workspace/env script below adds the profile's QML import path so
  # the compiled module resolves. The trade-off is documented in
  # docs/kubuntu-migration.md: the plugin is compiled against the pinned
  # Nix Qt/KF6/Plasma and must be live-verified on the distro Plasma 6.6
  # host.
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
  # Nokara is a pure-data Plasma applet: the pinned upstream revision ships
  # only metadata.json and contents/ (QML, JavaScript and the kcfg schema),
  # no compiled plugin. The derivation therefore copies data only — no build
  # step and no upstream install script — and the applet is linked into the
  # standard user XDG data directory below, exactly like Window Title and
  # PlasMusic Toolbar.
  nokara = pkgs.stdenvNoCC.mkDerivation {
    pname = "plasma-nokara";
    version = "v1-unstable-${nokaraSource.shortRev}";
    src = nokaraSource;
    dontBuild = true;
    installPhase = ''
      mkdir -p $out/share/plasma/plasmoids/com.n3thshan.nokara
      cp -r metadata.json contents $out/share/plasma/plasmoids/com.n3thshan.nokara/
    '';
  };
in
{
  # Independent user applications, plus the Nix-managed extension package
  # installed automatically by plasma-manager's panel module (Panel Colorizer
  # — see the extension comment above). Konsole, Kate, Dolphin, Spectacle
  # and the whole Plasma workspace are Kubuntu packages; the Nix profile
  # deliberately contains no KDE application, portal or session binaries.
  imports = [
    ./plasma-keybindings.nix
    ./plasma-rounded-corners.nix
    ./plasma-workspaces.nix
    ./plasma-move-follow.nix
  ];
  home.packages = [
    pkgs.noto-fonts
  ];

  # Kubuntu provides Mesa and the display stack. Disable Home Manager's
  # non-NixOS GPU integration, whose setup package would otherwise advertise
  # a /run/opengl-driver link built from Nix and warn on every activation;
  # injecting Nix GL drivers into the distro session is out of scope.
  targets.genericLinux.gpu.enable = false;

  # The repository owns GTK settings; replace existing unmanaged files.
  xdg.configFile."gtk-3.0/settings.ini".force = true;
  xdg.configFile."gtk-4.0/settings.ini".force = true;
  gtk = {
    enable = true;
    gtk2.force = true;
    theme = {
      name = "Dracula";
      package = pkgs.dracula-theme;
    };
    iconTheme.name = "Tela-dracula-dark";
    cursorTheme.name = "Dracula-cursors";
  };

  # Portable extension and theme assets as user data. Symlinks point into
  # the pinned store paths; Kubuntu's plasmashell/KWin resolve them through
  # the standard XDG user data location, so no Nix runtime is involved.
  xdg.dataFile = {
    "icons/Tela-dracula".source = "${pkgs.tela-icon-theme}/share/icons/Tela-dracula";
    "icons/Tela-dracula-dark".source = "${pkgs.tela-icon-theme}/share/icons/Tela-dracula-dark";
    "icons/Dracula-cursors".source = "${pkgs.dracula-theme}/share/icons/Dracula-cursors";
    "plasma/plasmoids/org.kde.windowtitle".source =
      "${windowTitle}/share/plasma/plasmoids/org.kde.windowtitle";
    "plasma/plasmoids/plasmusic-toolbar".source =
      "${pkgs.plasmusic-toolbar-data}/share/plasma/plasmoids/plasmusic-toolbar";
    "plasma/plasmoids/com.n3thshan.nokara".source =
      "${nokara}/share/plasma/plasmoids/com.n3thshan.nokara";
    "kwin/scripts/krohnkite".source = "${pkgs.kdePackages.krohnkite}/share/kwin/scripts/krohnkite";
    "color-schemes/Dracula.colors".source = "${pkgs.dracula-theme}/share/color-schemes/Dracula.colors";
    "konsole/Dracula.colorscheme".source = pkgs.fetchurl {
      url = "https://raw.githubusercontent.com/dracula/konsole/d525667c48b37f76aa28df8968e988ba219d4448/Dracula.colorscheme";
      hash = "sha256-zZM6THm3gq/C6RxB9tQ0IxO1DxFfQbei6vEZboicXos=";
    };
  };

  # plasma-manager's generated desktop scripts call the historical `qdbus`
  # command name. Kubuntu ships the Qt6 tool as /usr/bin/qdbus6 (package
  # qdbus-qt6); /usr/lib/qt6/bin/qdbus is not on the session PATH and
  # /usr/bin/qdbus exists only when the deprecated Qt5-era qtchooser is
  # installed. Provide the expected command as a user-local wrapper.
  # Home Manager exports XDG_BIN_HOME for this directory but does not add
  # it to the session PATH (xdg.localBinInPath defaults to false), so the
  # wrapper is invisible outside the autostart runner below, which prepends
  # it explicitly. Should ~/.local/bin ever join the session PATH anyway,
  # the wrapper only resolves `qdbus` to the distro Qt6 tool — the one
  # command of that name on stock Kubuntu — and never a Nix binary.
  home.file.".local/bin/qdbus" = {
    text = ''
      #!/bin/sh
      exec /usr/bin/qdbus6 "$@"
    '';
    executable = true;
  };

  # Session environment for the Nix-managed native extension. Plasma's own
  # startup sources ~/.config/plasma-workspace/env/*.sh (verified in
  # Plasma 6.6's startplasma.cpp runEnvironmentScripts). The script only
  # appends the profile's QML directory, which contains exactly the one
  # extension module (org.kde.plasma.panelcolorizer) — a unique import name
  # that no distro module uses, so nothing distro-owned is shadowed. No Qt
  # plugin path, portal or session variables may ever be added here;
  # check-home-config enforces the content.
  xdg.configFile."plasma-workspace/env/nix-native-extensions.sh" = {
    text = ''
      # Managed by Home Manager: QML import path for the Nix-managed Plasma
      # extension (Panel Colorizer). Sourced by startplasma.
      nix_qml_import_path="${config.home.profileDirectory}/lib/qt-6/qml"
      export QML_IMPORT_PATH="''${QML_IMPORT_PATH:+$QML_IMPORT_PATH:}$nix_qml_import_path"
      export QML2_IMPORT_PATH="''${QML2_IMPORT_PATH:+$QML2_IMPORT_PATH:}$nix_qml_import_path"
    '';
    executable = true;
  };

  # The pinned plasma-manager generates /bin/sh scripts with Bash-only ERR
  # traps (script/write_config-adjacent startup children use `trap ... ERR`),
  # which Ubuntu's Dash does not support: a failed application would be
  # stamped successful and never retried. Run each child explicitly with
  # pinned Bash, and prepend the shim directory plus /usr/bin so the distro
  # qdbus6/plasma-apply-* commands resolve inside the generated scripts.
  xdg.dataFile."plasma-manager/run_all.sh".text = lib.mkForce ''
    #!${pkgs.bash}/bin/bash
    export PATH="${config.home.homeDirectory}/.local/bin:/usr/bin:$PATH"
    restart_file="${config.xdg.dataHome}/plasma-manager/services_to_restart"
    rm -f "$restart_file" || exit 1
    status=0
    for script in "${config.xdg.dataHome}/plasma-manager/${config.programs.plasma.startup.scriptsDir}"/*.sh; do
      if [[ -x "$script" ]]; then
        if ! ${pkgs.bash}/bin/bash "$script"; then
          printf 'Plasma startup script failed: %s\\n' "$script" >&2
          status=1
        fi
      fi
    done
    if [[ -f "$restart_file" ]]; then
      while IFS= read -r service; do
        if ! /usr/bin/systemctl --user restart "$service"; then
          printf 'Plasma service restart failed: %s\\n' "$service" >&2
          status=1
        fi
      done < <(sort -u "$restart_file")
    fi
    exit "$status"
  '';

  programs.wofi = {
    enable = true;
    settings = {
      show = "drun";
      normal_window = true;
      allow_images = true;
      insensitive = true;
      width = 640;
      height = 420;
      # The distro Konsole is the configured terminal for terminal entries.
      term = "/usr/bin/konsole";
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
  programs.kate = {
    enable = true;
    # The pinned plasma-manager kate module installs cfg.package (default
    # pkgs.kdePackages.kate) into home.packages when enabled. Kubuntu owns
    # the Kate binary, so keep only the declarative editor settings.
    package = null;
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
      # Apply the distro global theme first, then override its palette with Dracula.
      lookAndFeel = "org.kde.breezedark.desktop";
      widgetStyle = "breeze";
      colorScheme = "Dracula";
      theme = "breeze-dark";
      cursor.theme = "Dracula-cursors";
    };

    # Use the blurred derivation for KScreenLocker
    kscreenlocker.appearance.wallpaper = "${blurredWallpaper}";

    # plasma-manager's workspace.iconTheme option would generate a startup
    # script invoking pkgs.kdePackages.plasma-workspace's plasma-changeicons
    # through a /nix/store path. The KConfig key is written directly and the
    # distro helper from Kubuntu's plasma-workspace runs instead.
    configFile."kdeglobals".Icons.Theme = "Tela-dracula-dark";
    startup.startupScript.apply-icons = {
      text = ''
        /usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons Tela-dracula-dark
      '';
      priority = 2;
    };
    configFile = {
      "ksmserverrc".General.loginMode = "emptySession";
      "plasmanotifyrc".Notifications.PopupPosition = "TopCenter";
      "kwinrc".Plugins = {
        krohnkiteEnabled = true;
        wobblywindowsEnabled = false;
      };
      "kwinrc".ElectricBorders = {
        Bottom = "None";
        BottomLeft = "None";
        BottomRight = "None";
        Left = "None";
        Right = "None";
        Top = "None";
        TopLeft = "None";
        TopRight = "None";
      };
      # Edge-triggered effects have separate KWin bindings from the
      # physical border actions above. Empty IntLists mean ElectricNone.
      "kwinrc".TouchEdges = {
        Bottom = "None";
        Left = "None";
        Right = "None";
        Top = "None";
      };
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
    panels = [
      {
        location = "top";
        height = 36;
        floating = false;
        widgets = [
          # "org.kde.plasma.kickoff"
          "plasmusic-toolbar"
          {
            name = "org.kde.windowtitle";
            config.Appearance.altTxt = ""; # "When title unavailable"
          }
          "org.kde.plasma.panelspacer"
          # Nokara replaces the retired Kara applet in the same left-side
          # position. It is a pure-data applet linked as user data above,
          # so it needs no profile package and no QML import-path entry.
          {
            name = "com.n3thshan.nokara";
            config.General = {
              # A single row of indicators for the selected workspace profile.
              desktopWrapOn = true;
              singleRow = true;
              showAddDesktop = false;
              hideSingleWorkspace = false;
              # 0 = custom indicator characters, 1 = workspace numbers.
              indicatorType = 1;
              activeText = "●";
              inactiveText = "○";
              activeTextYOffset = 0;
              dotSizeCustom = 12;
              spacingHorizontal = 10;
              spacingVertical = 4;
              boldOnActive = true;
              italicOnActive = false;
              highlightOnActive = true;
              middleButtonCommand = "Grid View";
            };
          }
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
