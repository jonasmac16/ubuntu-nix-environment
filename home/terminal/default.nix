{ pkgs, ... }:
{
  imports = [
    ./atuin.nix
    ./search.nix
    ./eza.nix
    ./git.nix
    ./micro.nix
    ./packages.nix
    ./pueue.nix
    ./rclone.nix
    ./ripgrep.nix
    ./tldr.nix
    ./tmux.nix
    ./yazi.nix
    ./zoxide.nix
  ];

  home.packages = with pkgs; [
    browsh
    fd
    (writeShellScriptBin "banner-color" ''
      ${figlet}/bin/figlet "$@" | ${dotacat}/bin/dotacat
    '')
  ];

  home.sessionVariables = {
    COLORTERM = "truecolor";
    MICRO_TRUECOLOR = "1";
  };

  home.shellAliases.clock = ''${pkgs.tty-clock}/bin/tty-clock -B -c -C 4 -f "%a, %d %b"'';
}
