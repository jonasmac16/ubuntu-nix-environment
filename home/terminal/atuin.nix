{ config, ... }:
{
  programs.atuin = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    flags = [ "--disable-up-arrow" ];
    settings = {
      update_check = false;
      style = "compact";
      theme.name = "dracula";
    };
    themes.dracula = {
      theme.name = "Dracula";
      colors = {
        Base = "#282a36";
        Red = "#ff5555";
        Green = "#50fa7b";
        Yellow = "#f1fa8c";
        Blue = "#bd93f9";
        Magenta = "#ff79c6";
        Cyan = "#8be9fd";
        Text = "#f8f8f2";
        Subtext1 = "#6272a4";
        Surface2 = "#44475a";
      };
    };
  };
}
