{
  config,
  lib,
  pkgs,
  dracula,
  ...
}:
{
  programs.eza = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    enableZshIntegration = config.programs.zsh.enable;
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
  programs.zsh.shellAliases = lib.mkIf config.programs.eza.enable {
    tree = "${pkgs.eza}/bin/eza --tree";
  };
  home.sessionVariables.EZA_COLORS = "di=38;2;189;147;249:*.nix=38;2;139;233;253:*.md=38;2;241;250;140";
}
