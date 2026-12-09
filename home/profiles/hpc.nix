{ pkgs, ... }:
{
  imports = [
    ../terminal/atuin.nix
    ../terminal/search.nix
    ../terminal/eza.nix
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
    micro
    yazi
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
  xdg.configFile."bmrc-hpc/nextflow.config".source = ../hpc/nextflow.config;
}
