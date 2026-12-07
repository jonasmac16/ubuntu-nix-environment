{ ... }:
{
  _module.args.dracula = {
    background = "#282a36";
    currentLine = "#44475a";
    foreground = "#f8f8f2";
    comment = "#6272a4";
    cyan = "#8be9fd";
    green = "#50fa7b";
    orange = "#ffb86c";
    pink = "#ff79c6";
    purple = "#bd93f9";
    red = "#ff5555";
    yellow = "#f1fa8c";
    selection = "#44475a";
    ansi = [
      "#21222c"
      "#ff5555"
      "#50fa7b"
      "#f1fa8c"
      "#bd93f9"
      "#ff79c6"
      "#8be9fd"
      "#f8f8f2"
      "#6272a4"
      "#ff6e6e"
      "#69ff94"
      "#ffffa5"
      "#d6acff"
      "#ff92df"
      "#a4ffff"
      "#ffffff"
    ];
  };

  home.sessionVariables = {
    COLORTERM = "truecolor";
    MICRO_TRUECOLOR = "1";
    BAT_THEME = "Dracula";
    EZA_COLORS = "di=38;2;189;147;249:*.nix=38;2;139;233;253:*.md=38;2;241;250;140";
  };
}
