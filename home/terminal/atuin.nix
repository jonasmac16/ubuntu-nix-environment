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
        Base = dracula.background;
        Red = dracula.red;
        Green = dracula.green;
        Yellow = dracula.yellow;
        Blue = dracula.purple;
        Magenta = dracula.pink;
        Cyan = dracula.cyan;
        Text = dracula.foreground;
        Subtext1 = dracula.comment;
        Surface2 = dracula.currentLine;
      };
    };
  };
}
