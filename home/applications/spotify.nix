{ config, spicePkgs, ... }:
{
  programs.spicetify = {
    enable = true;
    theme = spicePkgs.themes.catppuccin;
    colorScheme = config.desktop.theme.catppuccin.flavor;
  };
}
