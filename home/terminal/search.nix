{ config, ... }:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  palette = (import ../desktop/catppuccin-palette.nix).${flavor};
in
{
  programs.fzf = {
    enable = true;
    enableBashIntegration = true;
    enableZshIntegration = true;
    # Atuin owns Ctrl-R in both shells; retain fzf's other widgets.
    historyWidget.command = "";
    colors = {
      bg = palette.base;
      "bg+" = palette.surface0;
      fg = palette.text;
      "fg+" = palette.text;
      hl = palette.mauve;
      "hl+" = palette.peach;
      info = palette.teal;
      prompt = palette.peach;
      pointer = palette.peach;
      marker = palette.green;
      spinner = palette.yellow;
      header = palette.blue;
    };
  };
}
