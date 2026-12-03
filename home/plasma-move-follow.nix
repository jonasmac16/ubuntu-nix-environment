{ kwinScriptsSource, ... }:
{
  xdg.dataFile."kwin/scripts/move-windows-to-desktops" = {
    source = "${kwinScriptsSource}/move-windows-to-desktops";
  };
  programs.plasma.configFile."kwinrc".Plugins."move-windows-to-desktopsEnabled" = true;
}
