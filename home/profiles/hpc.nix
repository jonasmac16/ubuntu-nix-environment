{ pkgs, ... }:
{
  imports = [
    ../terminal/atuin.nix
    ../terminal/search.nix
    ../terminal/eza.nix
    ../terminal/micro.nix
    ../terminal/yazi.nix
    ../terminal/git.nix
    ../terminal/ripgrep.nix
    ../terminal/zoxide.nix
    ../terminal/tldr.nix
  ];
  home.packages = with pkgs; [
    nextflow
    datalad
    git-annex
    fd
    rsync
    rclone
    jq
    bat
    delta
    tmux
    curl
    wget
    zstd
    pigz
    unzip
    python3
    uv
  ];
  # Native startup files remain user-owned. Enter the approved runtime
  # explicitly and source the generated integration fragment there.
  programs.atuin.settings.auto_sync = false;
  programs.micro.settings.truecolor = pkgs.lib.mkForce false;
  xdg.desktopEntries = pkgs.lib.mkForce { };
  xdg.configFile."bmrc-hpc/bash-init".text = ''
    [[ $- == *i* ]] || return 0
    eval "$(starship init bash)"
    eval "$(zoxide init bash)"
    eval "$(atuin init bash --disable-up-arrow)"
  '';
  xdg.configFile."bmrc-hpc/zsh-init".text = ''
    [[ -o interactive ]] || return 0
    eval "$(starship init zsh)"
    eval "$(zoxide init zsh)"
    eval "$(atuin init zsh --disable-up-arrow)"
  '';
  xdg.configFile."bmrc-hpc/nextflow.config".source = ../hpc/nextflow.config;
}
