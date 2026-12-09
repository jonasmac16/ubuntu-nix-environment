{
  # KRunner and Baloo remain Kubuntu-owned; manage only user preferences.
  programs.plasma = {
    krunner.position = "center";
    configFile.baloofilerc = {
      "Basic Settings"."Indexing-Enabled" = true;
      General."only basic indexing" = false;
    };
  };
}
