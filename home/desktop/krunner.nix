{
  # KRunner and Baloo remain Kubuntu-owned; manage only user preferences.
  programs.plasma = {
    krunner = {
      position = "center";
      shortcuts.launch = [
        "Meta+D"
        "Alt+F2"
      ];
    };
    # Plasma 6.6 KCM stores ordered QStringList favourites in Plugins/Favorites.
    configFile.krunnerrc = {
      Plugins = {
        krunner_kwinEnabled = true;
        krunner_servicesEnabled = true;
        baloosearchEnabled = true;
        krunner_webshortcutsEnabled = true;
        # Activities runner ID supplied by the repository owner.
        "org.kde.activities2Enabled" = false;
        browserhistoryEnabled = false;
        krunner_colorsEnabled = false;
        "org.kde.datetimeEnabled" = false;
        krunner_sessionsEnabled = false;
        krunner_keysEnabled = false;
        helprunnerEnabled = false;
        krunner_konsoleprofilesEnabled = false;
        krunner_appstreamEnabled = false;
        # Other runners retain distro defaults until target inventory is verified.
      };
      "Plugins/Favorites".plugins = "krunner_kwin,krunner_services,baloosearch,krunner_webshortcuts";
    };
    configFile.baloofilerc = {
      "Basic Settings"."Indexing-Enabled" = true;
      General."only basic indexing" = false;
    };
    # Clear legacy shortcut entries without resetting other user settings.
    shortcuts."org.kde.krunner.desktop"._launch = [ ];
    shortcuts."plasma-manager-commands.desktop".launch-wofi = [ ];
  };
}
