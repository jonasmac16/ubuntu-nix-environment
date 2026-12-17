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
    # Load the pinned upstream tmux config files directly. The upstream
    # catppuccin.tmux shell wrapper uses run-shell and a child tmux command;
    # sourcing the same two config files avoids a PATH-dependent subprocess.
    extraConfig = ''
      set -g @catppuccin_flavor "${flavor}"
      set -g @catppuccin_window_status_style "rounded"
      set -g @catppuccin_pane_active_border_style "fg=${palette.peach}"
      source-file "${pkgs.tmuxPlugins.catppuccin}/share/tmux-plugins/catppuccin/catppuccin_options_tmux.conf"
      source-file "${pkgs.tmuxPlugins.catppuccin}/share/tmux-plugins/catppuccin/catppuccin_tmux.conf"
    ''
    + builtins.readFile ./tmux-bindings.conf
    + ''
      bind r source-file "${config.xdg.configHome}/tmux/tmux.conf"
      set -g status-left ""
      set -g status-right-length 100
      set -g status-right "#{E:@catppuccin_status_session} #[fg=${palette.text}]%H:%M "
    '';
  };
}
