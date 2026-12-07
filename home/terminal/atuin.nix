{ config, dracula, ... }:
{
  programs.atuin = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    enableZshIntegration = config.programs.zsh.enable;
    flags = [ "--disable-up-arrow" ];
    settings = {
      update_check = false;
      style = "compact";
      theme.name = "dracula";
    };
    themes.dracula = {
      theme.name = "Dracula";
      colors = {
        Base = dracula.foreground;
        AlertInfo = dracula.green;
        AlertWarn = dracula.orange;
        AlertError = dracula.red;
        Annotation = dracula.comment;
        Guidance = dracula.cyan;
        Important = dracula.purple;
        Title = dracula.pink;
        Muted = dracula.comment;
      };
    };
  };
}
