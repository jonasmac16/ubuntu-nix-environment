{ pkgs, ... }:
{
  imports = [
    ./palette.nix
    ./alacritty.nix
    ./atuin.nix
    ./eza.nix
    ./git.nix
    ./micro.nix
    ./pueue.nix
    ./rclone.nix
    ./ripgrep.nix
    ./starship.nix
    ./tldr.nix
    ./yazi.nix
    ./zoxide.nix
    ./packages.nix
  ];

  home.packages = with pkgs; [
    browsh
    fd
  ];

  programs.bash.shellAliases = {
    banner-color = ''\${pkgs.figlet}/bin/figlet "$@" | \${pkgs.dotacat}/bin/dotacat'';
    clock = ''\${pkgs.tty-clock}/bin/tty-clock -B -c -C 4 -f "%a, %d %b"'';
  };
  programs.zsh.shellAliases = {
    banner-color = ''\${pkgs.figlet}/bin/figlet "$@" | \${pkgs.dotacat}/bin/dotacat'';
    clock = ''\${pkgs.tty-clock}/bin/tty-clock -B -c -C 4 -f "%a, %d %b"'';
  };
}
