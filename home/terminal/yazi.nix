{ config, ... }:
let
  palette = (import ../desktop/catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
in
{
  programs.yazi = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    enableZshIntegration = config.programs.zsh.enable;
    settings.mgr = {
      show_hidden = false;
      show_symlink = true;
      sort_by = "natural";
      sort_dir_first = true;
      sort_sensitive = false;
      sort_reverse = false;
    };
    theme = {
      mgr = {
        cwd.fg = palette.teal;
        hovered = {
          fg = palette.base;
          bg = palette.mauve;
          bold = true;
        };
        preview_hovered = {
          fg = palette.base;
          bg = palette.mauve;
        };
        find_keyword = {
          fg = palette.peach;
          bold = true;
        };
        find_position.fg = palette.pink;
        marker_selected = {
          fg = palette.green;
          bg = palette.green;
        };
        marker_copied = {
          fg = palette.yellow;
          bg = palette.yellow;
        };
        marker_cut = {
          fg = palette.red;
          bg = palette.red;
        };
      };
    };
  };
  xdg.desktopEntries.yazi = {
    name = "Yazi";
    noDisplay = true;
  };
}
