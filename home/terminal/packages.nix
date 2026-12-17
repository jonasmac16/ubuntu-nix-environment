{ lib, pkgs, ... }:
let
  shellAliases = lib.mapAttrs (_: spec: "${pkgs.${spec.package}}/bin/${spec.command}${spec.args}") (
    import ./aliases.nix
  );
in
{
  home.packages = with pkgs; [
    bc
    batmon
    cyme
    dotacat
    dua
    duf
    entr
    figlet
    file
    frogmouth
    gping
    hr
    iw
    jpegoptim
    marp-cli
    mprocs
    optipng
    pciutils
    procs
    psmisc
    rsync
    sd
    speedtest-go
    stress-ng
    tty-clock
    unzip
    usbutils
    wget
    wget2
    writedisk
  ];
  programs.bash.shellAliases = shellAliases;
  programs.zsh.shellAliases = shellAliases;
}
