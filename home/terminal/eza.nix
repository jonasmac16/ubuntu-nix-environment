{
  config,
  lib,
  pkgs,
  ...
}:
let
  palette = (import ../desktop/catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
in
{
  programs.eza = {
    enable = true;
    enableBashIntegration = config.programs.bash.enable;
    enableZshIntegration = config.programs.zsh.enable;
    colors = "auto";
    theme = {
      filekinds.directory.foreground = palette.mauve;
      extensions.nix.foreground = palette.teal;
      extensions.md.foreground = palette.yellow;
    };
    extraOptions = [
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
}
