{ config, ... }:
{
  programs.zoxide = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    options = [
      "--cmd"
      "z"
    ];
  };
}
