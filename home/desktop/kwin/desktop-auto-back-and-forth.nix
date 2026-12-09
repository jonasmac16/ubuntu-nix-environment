{
  config,
  lib,
  desktopAutoBackAndForthSource,
  ...
}:
let
  desktopCount = builtins.length config.programs.plasma.kwin.virtualDesktops.names;
in
{
  # GPL-2.0-or-later upstream JavaScript; no native KDE runtime.
  xdg.dataFile."kwin/scripts/desktop-auto-back-and-forth".source =
    "${desktopAutoBackAndForthSource}/package";
  programs.plasma.configFile.kwinrc.Plugins."desktop-auto-back-and-forthEnabled" = true;
  programs.plasma.shortcuts.kwin = lib.listToAttrs (
    map (n: {
      name = "Switch to Desktop ${toString n} (AutoBackAndForth)";
      value = if n > desktopCount then [ ] else "Meta+${if n == 10 then "0" else toString n}";
    }) (lib.range 1 10)
  );
}
