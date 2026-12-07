{ config, dracula, ... }:
{
  programs.starship = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    enableZshIntegration = config.programs.zsh.enable;
    settings = {
      add_newline = false;
      palette = "dracula";
      palettes.dracula = {
        background = dracula.background;
        current_line = dracula.currentLine;
        foreground = dracula.foreground;
        comment = dracula.comment;
        cyan = dracula.cyan;
        green = dracula.green;
        orange = dracula.orange;
        pink = dracula.pink;
        purple = dracula.purple;
        red = dracula.red;
        yellow = dracula.yellow;
      };
      format = "$directory$git_branch$git_status$nix_shell$cmd_duration$character";
      directory.style = "bold purple";
      git_branch.style = "pink";
      git_status.style = "red";
      nix_shell.style = "cyan";
      cmd_duration.style = "orange";
      character = {
        success_symbol = "[❯](green)";
        error_symbol = "[❯](red)";
      };
    };
  };
}
