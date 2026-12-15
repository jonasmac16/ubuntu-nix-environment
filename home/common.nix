{ lib, nixGLPackages, ... }:
{
  imports = [
    ./desktop
    # ./network-shares.nix # NAS shares remain disabled.
    ./applications
    ./shell
    ./terminal
  ];
  home.username = "jonas";
  home.homeDirectory = "/home/jonas";
  # 26.11 is an explicit, user-directed migration from the previous 25.11
  # baseline, not a routine bump: state versions control default changes of
  # stateful data. It was checked against the pinned Home Manager: the
  # value is in its supported enum, and the 26.11 release's state-version
  # delta (Darwin Firefox configPath, notmuch defaults, zellij KDL
  # escaping, claude-code configDir — see its rl-2611.md) touches no option
  # this configuration uses; the Linux Firefox profile path is additionally
  # pinned explicitly in home/applications/firefox/default.nix. Revisit this comment whenever a
  # module gains a state-version-dependent option.
  home.stateVersion = "26.11";
  # Replace Ubuntu's skeleton Bash startup files without Home Manager
  # backups: differing existing contents and foreign symlinks at these
  # paths are permanently lost on activation. A real directory at one of
  # these paths still aborts activation and needs manual resolution; the
  # forced paths are prefix-matched by Home Manager.
  home.file = {
    # NAS mounts remain disabled; enable alongside ansible/site.yml.
    # "NAS-NFS".source = config.lib.file.mkOutOfStoreSymlink "/mnt/nas/nfs";
    # "NAS-SMB".source = config.lib.file.mkOutOfStoreSymlink "/mnt/nas/smb";
    ".bashrc".force = true;
    ".profile".force = true;
    ".bash_profile".force = true;
  };
  # Remove Kubuntu 26.04's /etc/skel onboarding links from the user's
  # desktop. Keep this narrowly scoped; user-created desktop files are untouched.
  home.activation.removeKubuntuOnboardingLinks = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    for name in org.kubuntu.driver.manager.desktop org.kubuntu.web.home.desktop org.kfocus.web.howtos.desktop; do
      path="$HOME/Desktop/$name"
      if [[ -L "$path" ]]; then
        run rm -f -- "$path"
      fi
    done
  '';

  programs.home-manager.enable = true;
  # Keep the generic Linux integration that independent Nix applications
  # (Firefox, Zotero, Wofi) need on a non-NixOS desktop: the Nix profile's
  # share directories and session-variable script. The desktop stack itself
  # is Kubuntu-owned; home/desktop/default.nix disables the Nix GPU driver integration.
  targets.genericLinux.enable = true;
  # Application-local graphics libraries only; Kubuntu owns the desktop GPU stack.
  targets.genericLinux.nixGL = {
    packages = nixGLPackages;
    defaultWrapper = "mesa";
    vulkan.enable = false;
  };
  fonts.fontconfig = {
    enable = true;
    defaultFonts.monospace = [
      "FiraCode Nerd Font Mono"
      "Symbols Nerd Font Mono"
      "Noto Sans Mono"
    ];
  };
  xdg.enable = true;

  # Enable the modern Nix CLI and flakes for interactive user commands.
  # Keep the system daemon and its configuration distro/installer-owned.
  xdg.configFile."nix/nix.conf".text = ''
    extra-experimental-features = nix-command flakes
  '';
}
