{ lib, ... }:
{
  imports = [
    ./desktop
    ./terminal
    # ./network-shares.nix # NAS shares remain disabled.
    ./applications
  ];
  home.username = "jonas";
  home.homeDirectory = "/home/jonas";
  home.stateVersion = "26.11";
  home.file = {
    ".bashrc".force = true;
    ".profile".force = true;
    ".bash_profile".force = true;
  };
  home.activation.removeKubuntuOnboardingLinks = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    for name in org.kubuntu.driver.manager.desktop org.kubuntu.web.home.desktop org.kfocus.web.howtos.desktop; do
      path="$HOME/Desktop/$name"
      if [[ -L "$path" ]]; then
        run rm -f -- "$path"
      fi
    done
  '';

  programs.home-manager.enable = true;
  programs.bash.enable = true;
  programs.zsh = {
    enable = true;
    # Ansible installs the stable distro login shell; Home Manager owns its configuration.
    package = null;
    # Load the multi-user Nix environment before interactive integrations.
    envExtra = ''
      if [ -r /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh ]; then
        . /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh
      fi
    '';

    enableCompletion = true;
    autosuggestion.enable = true;
    syntaxHighlighting.enable = true;
    history = {
      size = 100000;
      save = 100000;
      share = true;
      ignoreDups = true;
      ignoreSpace = true;
      extended = true;
    };
  };

  targets.genericLinux.enable = true;
  fonts.fontconfig.enable = true;
  xdg.enable = true;
  xdg.configFile."nix/nix.conf".text = ''
    extra-experimental-features = nix-command flakes
  '';
}
