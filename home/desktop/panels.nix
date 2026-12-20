{ ... }:
{
  programs.plasma.panels = [
    {
      location = "top";
      height = 36;
      floating = false;
      opacity = "translucent";
      widgets = [
        "org.kde.plasma.kickoff"
        "plasmusic-toolbar"
        {
          name = "org.kde.windowtitle";
          config.Appearance.altTxt = "";
        }
        "org.kde.plasma.panelspacer"
        {
          name = "com.n3thshan.nokara";
          config.General = {
            desktopWrapOn = true;
            singleRow = true;
            showAddDesktop = false;
            hideSingleWorkspace = false;
            indicatorType = 1;
            activeText = "●";
            inactiveText = "○";
            activeTextYOffset = 0;
            dotSizeCustom = 14;
            spacingHorizontal = 16;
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
            globalSettings = builtins.toJSON {
              nativePanel.background = {
                enabled = true;
                opacity = 0;
                shadow = true;
              };
              panel.normal = {
                enabled = true;
                blurBehind = true;
                backgroundColor = {
                  enabled = true;
                  systemColor = "backgroundColor";
                  systemColorSet = "View";
                  alpha = 0.8;
                  sourceType = 1;
                };
              };
              widgets.normal = {
                enabled = true;
                foregroundColor = {
                  enabled = true;
                  systemColor = "textColor";
                  systemColorSet = "View";
                  sourceType = 1;
                };
              };
            };
          };
        }
      ];
    }
  ];
}
