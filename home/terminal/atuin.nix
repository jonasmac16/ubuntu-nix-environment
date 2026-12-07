{ config, ... }:
{
  programs.atuin = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    flags = [ "--disable-up-arrow" ];
    settings = {
      update_check = false;
      style = "compact";
    };
  };
}
