{
  config,
  lib,
  pkgs,
  ...
}:
{
  programs.eza = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    extraOptions = [
      "--color=always"
      "--group-directories-first"
      "--header"
      "--time-style=long-iso"
    ];
    git = true;
    icons = "auto";
  };
  programs.bash.shellAliases = lib.mkIf config.programs.eza.enable {
    tree = "${pkgs.eza}/bin/eza --tree";
  };
}
