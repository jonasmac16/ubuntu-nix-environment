# Desktop aliases and their optional native HPC equivalents.
# Omit hardware inspection, network benchmarking and daemon tooling on BMRC.
{
  glow = {
    package = "frogmouth";
    command = "frogmouth";
    args = "";
  };
  lsusb = {
    package = "cyme";
    command = "cyme";
    args = " --headings";
    hpc = false;
  };
  ip = {
    package = "iproute2";
    command = "ip";
    args = " --color --brief";
  };
  hr = {
    package = "hr";
    command = "hr";
    args = '' "─━"'';
  };
  speedtest = {
    package = "speedtest-go";
    command = "speedtest-go";
    args = "";
    hpc = false;
  };
  banner = {
    package = "figlet";
    command = "figlet";
    args = "";
  };
  dmesg = {
    package = "util-linux";
    command = "dmesg";
    args = " --human --color=always";
    hpc = false;
  };
  egrep = {
    package = "gnugrep";
    command = "egrep";
    args = " --color=auto";
    nativeCommand = "grep";
    nativeArgs = " -E --color=auto";
  };
  fgrep = {
    package = "gnugrep";
    command = "fgrep";
    args = " --color=auto";
    nativeCommand = "grep";
    nativeArgs = " -F --color=auto";
  };
  grep = {
    package = "gnugrep";
    command = "grep";
    args = " --color=auto";
  };
  rsync-copy = {
    package = "rsync";
    command = "rsync";
    args = " --archive --block-size=131072 --human-readable --info=progress2 --inplace --no-compress --partial --stats";
  };
  rsync-mirror = {
    package = "rsync";
    command = "rsync";
    args = " --archive --block-size=131072 --delete --human-readable --info=progress2 --inplace --no-compress --partial --stats";
  };
}
