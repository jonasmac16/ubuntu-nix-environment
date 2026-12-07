{
  config,
  pkgs,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  catppuccinAlacritty = pkgs.fetchFromGitHub {
    owner = "catppuccin";
    repo = "alacritty";
    rev = "f6cb5a5c2b404cdaceaff193b9c52317f62c62f7";
    hash = "sha256-H8bouVCS46h0DgQ+oYY8JitahQDj0V9p2cOoD4cQX+Q=";
  };
in
{
  programs.alacritty = {
    enable = true;
    settings = {
      general.import = [ "${catppuccinAlacritty}/catppuccin-${flavor}.toml" ];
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
