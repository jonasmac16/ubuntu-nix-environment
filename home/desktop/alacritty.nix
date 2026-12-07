{
  config,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
in
{
  programs.alacritty = {
    enable = true;
    theme = "catppuccin_${flavor}";
    settings = {
      window = {
        opacity = 0.90;
        blur = true;
        dimensions = {
          columns = 132;
          lines = 50;
        };
        padding = {
          x = 6;
          y = 6;
        };
      };
      font.normal.family = "Noto Sans Mono";
      font.size = 11;
      selection.save_to_clipboard = true;
      scrolling.history = 16384;
    };
  };
}
