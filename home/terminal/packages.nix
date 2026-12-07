{ pkgs, ... }:
let
  shellAliases = {
    glow = "\${pkgs.frogmouth}/bin/frogmouth";
    lsusb = "\${pkgs.cyme}/bin/cyme --headings";
    ip = "\${pkgs.iproute2}/bin/ip --color --brief";
    hr = ''\${pkgs.hr}/bin/hr "─━"'';
    speedtest = "\${pkgs.speedtest-go}/bin/speedtest-go";
    banner = "\${pkgs.figlet}/bin/figlet";
    dmesg = "\${pkgs.util-linux}/bin/dmesg --human --color=always";
    egrep = "\${pkgs.gnugrep}/bin/egrep --color=auto";
    fgrep = "\${pkgs.gnugrep}/bin/fgrep --color=auto";
    grep = "\${pkgs.gnugrep}/bin/grep --color=auto";
    rsync-copy = "\${pkgs.rsync}/bin/rsync --archive --block-size=131072 --human-readable --info=progress2 --inplace --no-compress --partial --stats";
    rsync-mirror = "\${pkgs.rsync}/bin/rsync --archive --block-size=131072 --delete --human-readable --info=progress2 --inplace --no-compress --partial --stats";
  };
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
