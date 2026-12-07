{ ... }:
{
  programs.plasma = {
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
              dotSizeCustom = 14;
              spacingHorizontal = 16;
              spacingVertical = 4;
              boldOnActive = true;
              italicOnActive = false;
              highlightOnActive = false; # Highlight the number itself, not its background.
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
                  # Preserve applet-specific foreground colors (including Nokara).
                  foregroundColor = {
                    enabled = false;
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
