{ dracula, pkgs, ... }:
{
  programs.kitty = {
    enable = true;
    font = {
      name = "FiraCode Nerd Font Mono";
      size = 12;
    };
    settings = {
      background = dracula.background;
      foreground = dracula.foreground;
      selection_background = dracula.selection;
      selection_foreground = dracula.foreground;
      cursor = dracula.foreground;
      cursor_text_color = dracula.background;
      url_color = dracula.cyan;
      active_border_color = dracula.purple;
      inactive_border_color = dracula.currentLine;
      bell_border_color = dracula.orange;
      visual_bell_color = dracula.currentLine;
      color0 = "#21222c";
      color1 = dracula.red;
      color2 = dracula.green;
      color3 = dracula.yellow;
      color4 = dracula.purple;
      color5 = dracula.pink;
      color6 = dracula.cyan;
      color7 = dracula.foreground;
      color8 = dracula.comment;
      color9 = "#ff6e6e";
      color10 = "#69ff94";
      color11 = "#ffffa5";
      color12 = "#d6acff";
      color13 = "#ff92df";
      color14 = "#a4ffff";
      color15 = "#ffffff";
      cursor_blink_interval = 0.75;
      cursor_shape = "block";
      cursor_shape_unfocused = "hollow";
      cursor_stop_blinking_after = 0;
      scrollback_indicator_opacity = 0.5;
      scrollback_lines = 16384;
      scrollback_pager_history_size = 0;
      draw_minimal_borders = "yes";
      window_border_width = "1pt";
      window_margin_width = 0;
      single_window_margin_width = 0;
      sync_to_monitor = "yes";
      term = "xterm-kitty";
      copy_on_select = true;
      mouse_hide_wait = 0;
      strip_trailing_spaces = "smart";
      wheel_scroll_multiplier = 5;
      enable_audio_bell = false;
      visual_bell_duration = 0.25;
      confirm_os_window_close = 0;
      update_check_interval = 0;
      hide_window_decorations = false;
      wayland_titlebar_color = "background";
    };
    shellIntegration = {
      enableBashIntegration = true;
      enableZshIntegration = true;
    };
    extraConfig = ''
      cursor_trail 500
      cursor_trail_decay 0.175 0.425
      cursor_trail_start_threshold 2
    '';
  };
  home.sessionVariables.TERMINAL = "\${pkgs.kitty}/bin/kitty";
}
