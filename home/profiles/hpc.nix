{ pkgs, ... }:
{
  imports = [
    ../terminal/atuin.nix
    ../terminal/search.nix
    ../terminal/eza.nix
    ../terminal/micro.nix
    ../terminal/yazi.nix
    ../terminal/ripgrep.nix
    ../terminal/zoxide.nix
    ../terminal/tldr.nix
  ];
  home.packages = with pkgs; [
    fd
    bat
    delta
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
  # Native tmux reads this explicitly; do not install tmux or replace ~/.tmux.conf.
  xdg.configFile."bmrc-hpc/tmux.conf".text = ''
    set -g mouse on
    set -g history-limit 10000
    set -g status-style "bg=default,fg=cyan"
    set -g pane-active-border-style "fg=yellow"
  '';
}
