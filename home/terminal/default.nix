{ pkgs, lib, ... }:
{
  imports = [
    ./palette.nix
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
    eza
    atuin
    browsh
    fd
    git
    micro
    pueue
    rclone
    ripgrep
    starship
    tlrc
    yazi
    zoxide
  ];

  programs.bash.shellAliases = {
    banner = "${pkgs.figlet}/bin/figlet";
    banner-color = ''${pkgs.figlet}/bin/figlet "$@" | ${pkgs.dotacat}/bin/dotacat'';
    clock = ''${pkgs.tty-clock}/bin/tty-clock -B -c -C 4 -f "%a, %d %b"'';
    dmesg = "${pkgs.util-linux}/bin/dmesg --human --color=always";
    egrep = "${pkgs.gnugrep}/bin/egrep --color=auto";
    fgrep = "${pkgs.gnugrep}/bin/fgrep --color=auto";
    glow = "${pkgs.frogmouth}/bin/frogmouth";
    grep = "${pkgs.gnugrep}/bin/grep --color=auto";
    hr = ''${pkgs.hr}/bin/hr "─━"'';
    ip = "${pkgs.iproute2}/bin/ip --color --brief";
    lsusb = "${pkgs.cyme}/bin/cyme --headings";
    rsync-copy = ''${pkgs.rsync}/bin/rsync --archive --block-size=131072 --human-readable --info=progress2 --inplace --no-compress --partial --stats'';
    rsync-mirror = ''${pkgs.rsync}/bin/rsync --archive --block-size=131072 --delete --human-readable --info=progress2 --no-compress --inplace --partial --stats'';
    speedtest = "${pkgs.speedtest-go}/bin/speedtest-go";
  };
}
