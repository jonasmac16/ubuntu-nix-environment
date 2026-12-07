{ dracula, pkgs, ... }:
{
  home.packages = [ pkgs.nerd-fonts.fira-code ];

  programs.alacritty = {
    enable = true;
    # Use Kubuntu's graphics libraries with the distro executable.
    package = null;
    settings = {
      general.live_config_reload = true;
      env.TERM = "alacritty";
      window = {
        dimensions = {
          columns = 132;
          lines = 50;
        };
        padding = {
          x = 5;
          y = 5;
        };
        dynamic_padding = true;
        decorations = "Full";
        opacity = 1.0;
      };
      scrolling = {
        history = 16384;
        multiplier = 3;
      };
      font = {
        normal.family = "FiraCode Nerd Font Mono";
        bold.family = "FiraCode Nerd Font Mono";
        italic.family = "FiraCode Nerd Font Mono";
        bold_italic.family = "FiraCode Nerd Font Mono";
        size = 12.0;
        builtin_box_drawing = true;
      };
      cursor = {
        style = {
          shape = "Block";
          blinking = "Always";
        };
        blink_interval = 750;
        unfocused_hollow = true;
      };
      selection.save_to_clipboard = true;
      mouse.bindings = [
        {
          mouse = "Middle";
          action = "Paste";
        }
      ];
      terminal.shell = {
        program = "/usr/bin/zsh";
        args = [ "--interactive" ];
      };
      colors = {
        primary = {
          background = dracula.background;
          foreground = dracula.foreground;
          bright_foreground = "#ffffff";
          dim_foreground = dracula.comment;
        };
        cursor = {
          text = dracula.background;
          cursor = dracula.foreground;
        };
        selection = {
          text = dracula.foreground;
          background = dracula.selection;
        };
        normal = {
          black = "#21222c";
          red = dracula.red;
          green = dracula.green;
          yellow = dracula.yellow;
          blue = dracula.purple;
          magenta = dracula.pink;
          cyan = dracula.cyan;
          white = dracula.foreground;
        };
        bright = {
          black = dracula.comment;
          red = "#ff6e6e";
          green = "#69ff94";
          yellow = "#ffffa5";
          blue = "#d6acff";
          magenta = "#ff92df";
          cyan = "#a4ffff";
          white = "#ffffff";
        };
        dim = {
          black = "#191a21";
          red = "#cc4444";
          green = "#40c866";
          yellow = "#c1c86a";
          blue = "#9780c6";
          magenta = "#cc5fa2";
          cyan = "#70bacb";
          white = "#c6c6c0";
        };
      };
      bell.duration = 0;
    };
  };
  home.sessionVariables.TERMINAL = "/usr/bin/alacritty";
}
