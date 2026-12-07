{ config, ... }:
let
  palette = (import ../desktop/catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
in
{
  programs.micro = {
    enable = true;
    settings = {
      colorscheme = "catppuccin";
      autosu = true;
      diffgutter = true;
      paste = true;
      rmtrailingws = true;
      savecursor = true;
      saveundo = true;
      scrollbar = true;
      scrollbarchar = "┇";
      scrollmargin = 4;
      scrollspeed = 1;
      truecolor = true;
    };
  };
  xdg.configFile."micro/colorschemes/catppuccin.micro".text = ''
    color-link default "${palette.text},${palette.base}"
    color-link comment "${palette.overlay0}"
    color-link identifier "${palette.blue}"
    color-link constant "${palette.peach}"
    color-link statement "${palette.mauve}"
    color-link string "${palette.green}"
    color-link selection "${palette.text},${palette.surface1}"
    color-link error "${palette.red}"
  '';
  xdg.desktopEntries.micro = {
    name = "Micro";
    noDisplay = true;
  };
}
