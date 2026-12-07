# Ordered desktop templates. List position determines the numeric shortcut.
{
  compact = {
    rows = 1;
    desktops = [
      {
        name = "Web";
        apps = [
          "firefox"
          "chromium"
        ];
      }
      {
        name = "Research";
        apps = [
          "zotero"
          "okular"
          "rstudio"
          "matlab"
          "jupyter"
          "fiji"
        ];
      }
      {
        name = "Writing";
        apps = [
          "libreoffice"
          "obsidian"
          "inkscape"
          "gimp"
          "krita"
        ];
      }
      {
        name = "Development";
        apps = [
          "vscode"
          "kate"
          "neovide"
          "konsole"
          "kitty"
          "alacritty"
        ];
      }
      {
        name = "Comms";
        apps = [
          "thunderbird"
          "teams"
          "slack"
          "signal"
        ];
      }
      {
        name = "Utilities";
        apps = [
          "spotify"
          "vlc"
          "elisa"
          "dolphin"
          "settings"
          "monitor"
        ];
      }
    ];
  };
  minimal = {
    rows = 1;
    desktops = [
      {
        name = "Web";
        apps = [
          "firefox"
          "chromium"
        ];
      }
      {
        name = "Work";
        apps = [
          "zotero"
          "okular"
          "libreoffice"
          "obsidian"
          "rstudio"
          "matlab"
          "jupyter"
          "inkscape"
          "gimp"
          "krita"
          "fiji"
        ];
      }
      {
        name = "Code";
        apps = [
          "vscode"
          "kate"
          "neovide"
          "konsole"
          "kitty"
          "alacritty"
        ];
      }
      {
        name = "Other";
        apps = [
          "thunderbird"
          "teams"
          "slack"
          "signal"
          "spotify"
          "vlc"
          "elisa"
          "dolphin"
          "settings"
          "monitor"
        ];
      }
    ];
  };
  research = {
    rows = 1;
    desktops = [
      {
        name = "Web";
        apps = [
          "firefox"
          "chromium"
        ];
      }
      {
        name = "Literature";
        apps = [
          "zotero"
          "okular"
        ];
      }
      {
        name = "Writing";
        apps = [
          "libreoffice"
          "obsidian"
        ];
      }
      {
        name = "Code";
        apps = [
          "vscode"
          "kate"
          "neovide"
        ];
      }
      {
        name = "Compute";
        apps = [
          "konsole"
          "kitty"
          "alacritty"
        ];
      }
      {
        name = "Data";
        apps = [
          "rstudio"
          "matlab"
          "jupyter"
        ];
      }
      {
        name = "Figures";
        apps = [
          "inkscape"
          "gimp"
          "krita"
          "fiji"
        ];
      }
      {
        name = "Comms";
        apps = [
          "thunderbird"
          "teams"
          "slack"
          "signal"
        ];
      }
      {
        name = "Media";
        apps = [
          "spotify"
          "vlc"
          "elisa"
        ];
      }
      {
        name = "System";
        apps = [
          "dolphin"
          "settings"
          "monitor"
        ];
      }
    ];
  };
}
