{
  config,
  pkgs,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
in
{
  programs.alacritty = {
    enable = true;
    # The native theme option reads package.version, which is unavailable
    # when the executable is owned by Ubuntu. Import only the theme data.
    package = null;
    settings = {
      general.import = [ "${pkgs.alacritty-theme}/share/alacritty-theme/catppuccin_${flavor}.toml" ];
      window = {
        opacity = 0.8;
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
      font.normal.family = "JetBrainsMono Nerd Font Mono";
      font.size = 11;
      selection.save_to_clipboard = true;
      scrolling.history = 16384;
    };
  };
}
