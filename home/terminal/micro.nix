{ ... }:
{
  programs.micro = {
    enable = true;
    settings = {
      colorscheme = "dracula";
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
  xdg.desktopEntries.micro = {
    name = "Micro";
    noDisplay = true;
  };
}
