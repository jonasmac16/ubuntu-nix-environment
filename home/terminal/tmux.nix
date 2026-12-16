{
  config,
  pkgs,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  palette = (import ../desktop/catppuccin-palette.nix).${flavor};
in
{
  programs.tmux = {
    enable = true;
    mouse = true;
    historyLimit = 10000;
    terminal = "screen-256color";
    plugins = [
      {
        plugin = pkgs.tmuxPlugins.catppuccin;
        extraConfig = ''
          set -g @catppuccin_flavor "${flavor}"
          set -g @catppuccin_window_status_style "rounded"
          set -g @catppuccin_pane_active_border_style "fg=${palette.peach}"
        '';
      }
    ];
    extraConfig = builtins.readFile ./tmux-bindings.conf + ''
      bind r source-file "${config.xdg.configHome}/tmux/tmux.conf"
      set -g status-left ""
      set -g status-right-length 100
      set -g status-right "#{E:@catppuccin_status_session} #[fg=${palette.text}]%H:%M "
    '';
  };
}
