{ config, ... }:
let
  palette = (import ../desktop/catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
in
{
  programs.atuin = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    enableZshIntegration = config.programs.zsh.enable;
    flags = [ "--disable-up-arrow" ];
    settings = {
      update_check = false;
      style = "compact";
      theme.name = "catppuccin";
    };
    themes.catppuccin = {
      theme.name = "Catppuccin";
      colors = {
        Base = palette.text;
        AlertInfo = palette.green;
        AlertWarn = palette.peach;
        AlertError = palette.red;
        Annotation = palette.overlay0;
        Guidance = palette.teal;
        Important = palette.mauve;
        Title = palette.pink;
        Muted = palette.overlay0;
      };
    };
  };
}
