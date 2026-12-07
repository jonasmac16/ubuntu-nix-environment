{ config, ... }:
{
  programs.starship = {
    enable = true;
    enableBashIntegration = true;
    enableZshIntegration = true;
    settings = {
      add_newline = false;
      command_timeout = 1000;
      palette = config.desktop.theme.catppuccin.flavor;
      palettes = import ../desktop/catppuccin-palette.nix;
      format = "$username$hostname$directory$git_branch$git_status$nix_shell$cmd_duration$line_break$character";
      username = {
        show_always = true;
        format = "[$user]($style) ";
        style_user = "bold peach";
        style_root = "bold red";
      };
      hostname = {
        ssh_only = true;
        format = "[@$hostname]($style) ";
        style = "bold lavender";
      };
      directory = {
        truncation_length = 3;
        truncate_to_repo = true;
        style = "bold blue";
        read_only = " 󰌾";
      };
      git_branch = {
        format = "on [$symbol$branch]($style) ";
        symbol = " ";
        style = "bold mauve";
      };
      git_status = {
        format = "([$all_status$ahead_behind]($style) )";
        style = "bold peach";
      };
      nix_shell = {
        format = "via [$symbol$name]($style) ";
        symbol = " ";
        style = "bold teal";
      };
      cmd_duration = {
        min_time = 2000;
        format = "took [$duration]($style) ";
        style = "yellow";
      };
      character = {
        success_symbol = "[❯](bold peach)";
        error_symbol = "[❯](bold red)";
        vimcmd_symbol = "[❮](bold green)";
      };
      time.disabled = true;
    };
  };
}
