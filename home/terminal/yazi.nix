{ dracula, config, ... }:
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
        cwd.fg = dracula.cyan;
        hovered = {
          fg = dracula.background;
          bg = dracula.purple;
          bold = true;
        };
        preview_hovered = {
          fg = dracula.background;
          bg = dracula.purple;
        };
        find_keyword = {
          fg = dracula.orange;
          bold = true;
        };
        find_position.fg = dracula.pink;
        marker_selected = {
          fg = dracula.green;
          bg = dracula.green;
        };
        marker_copied = {
          fg = dracula.yellow;
          bg = dracula.yellow;
        };
        marker_cut = {
          fg = dracula.red;
          bg = dracula.red;
        };
      };
    };
  };
  xdg.desktopEntries.yazi = {
    name = "Yazi";
    noDisplay = true;
  };
}
