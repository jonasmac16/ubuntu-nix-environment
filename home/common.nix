{ lib, ... }:
{
  imports = [
    ./desktop
    # ./network-shares.nix # NAS shares remain disabled.
    ./applications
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
  programs.bash.enable = true;
  programs.zsh = {
    enable = true;
    package = null;
    enableCompletion = true;
    autosuggestion.enable = true;
    syntaxHighlighting.enable = true;
    dotDir = ".config/zsh";
    history = {
      path = "$HOME/.local/share/zsh/history";
      size = 50000;
      save = 50000;
      extended = true;
      share = true;
      ignoreDups = true;
      ignoreSpace = true;
      expireDuplicatesFirst = true;
    };
    shellAliases = {
      ll = "ls -alF";
      la = "ls -A";
      l = "ls -CF";
    };
    initContent = lib.mkBefore ''
      # Initialize Nix for interactive Zsh sessions on this multi-user host.
      if [[ -r /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh ]]; then
        source /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh
      fi

      # Keep the active Home Manager application profile on PATH.
      typeset -U path PATH
      path=("$HOME/.nix-profile/bin" $path)
    '';
  };

  programs.starship = {
    enable = true;
    enableBashIntegration = true;
    enableZshIntegration = true;
    settings = {
      add_newline = false;
      command_timeout = 1000;
      palette = "catppuccin_mocha";
      palettes.catppuccin_mocha = {
        rosewater = "#f5e0dc";
        flamingo = "#f2cdcd";
        pink = "#f5c2e7";
        mauve = "#cba6f7";
        red = "#f38ba8";
        maroon = "#eba0ac";
        peach = "#fab387";
        yellow = "#f9e2af";
        green = "#a6e3a1";
        teal = "#94e2d5";
        sky = "#89dceb";
        sapphire = "#74c7ec";
        blue = "#89b4fa";
        lavender = "#b4befe";
        text = "#cdd6f4";
        subtext1 = "#bac2de";
        subtext0 = "#a6adc8";
        overlay2 = "#9399b2";
        overlay1 = "#7f849c";
        overlay0 = "#6c7086";
        surface2 = "#585b70";
        surface1 = "#45475a";
        surface0 = "#313244";
        base = "#1e1e2e";
        mantle = "#181825";
        crust = "#11111b";
      };
      format = "$username$hostname$directory$git_branch$git_status$nix_shell$cmd_duration$line_break$character";
      username = {
        show_always = true;
        format = "[$user]($style) ";
        style_user = "bold peach";
        style_root = "bold red";
      };
      hostname = {
        ssh_only = true;
        format = "[@$hostname]($style) ";
        style = "bold lavender";
      };
      directory = {
        truncation_length = 3;
        truncate_to_repo = true;
        style = "bold blue";
        read_only = " 󰌾";
      };
      git_branch = {
        format = "on [$symbol$branch]($style) ";
        symbol = " ";
        style = "bold mauve";
      };
      git_status = {
        format = "([$all_status$ahead_behind]($style) )";
        style = "bold peach";
      };
      nix_shell = {
        format = "via [$symbol$name]($style) ";
        symbol = " ";
        style = "bold teal";
      };
      cmd_duration = {
        min_time = 2000;
        format = "took [$duration]($style) ";
        style = "yellow";
      };
      character = {
        success_symbol = "[❯](bold peach)";
        error_symbol = "[❯](bold red)";
        vimcmd_symbol = "[❮](bold green)";
      };
      time.disabled = true;
    };
  };
  # Keep the generic Linux integration that independent Nix applications
  # (Firefox, Zotero, Wofi) need on a non-NixOS desktop: the Nix profile's
  # share directories and session-variable script. The desktop stack itself
  # is Kubuntu-owned; home/desktop/default.nix disables the Nix GPU driver integration.
  targets.genericLinux.enable = true;
  fonts.fontconfig.enable = true;
  xdg.enable = true;

  # Enable the modern Nix CLI and flakes for interactive user commands.
  # Keep the system daemon and its configuration distro/installer-owned.
  xdg.configFile."nix/nix.conf".text = ''
    extra-experimental-features = nix-command flakes
  '';
}
