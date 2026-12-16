{
  config,
  lib,
  pkgs,
  ...
}:
let
  palette = (import ../desktop/catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
  nativeAliases = lib.filterAttrs (_: spec: spec.hpc or true) (import ../terminal/aliases.nix) // {
    clock = {
      command = "tty-clock";
      args = '' -B -c -C 4 -f "%a, %d %b"'';
    };
  };
  ezaAliases = {
    inherit (config.programs.bash.shellAliases) eza tree;
    l = "eza";
    ls = "eza";
    ll = "eza -l";
    la = "eza -a";
    lt = "eza --tree";
    lla = "eza -la";
  };
  aliasInit =
    lib.concatStringsSep "\n" (
      lib.mapAttrsToList (
        name: spec:
        let
          command = spec.nativeCommand or spec.command;
          args = spec.nativeArgs or spec.args;
        in
        ''
          if command -v ${lib.escapeShellArg command} >/dev/null 2>&1; then
            alias ${name}=${lib.escapeShellArg (command + args)}
          fi
        ''
      ) nativeAliases
      ++ lib.mapAttrsToList (name: value: "alias ${name}=${lib.escapeShellArg value}") ezaAliases
    );
in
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
  # explicitly; interactive Bash entry loads the generated fragment.
  programs.yazi.package = pkgs.yazi.override {
    optionalDeps = with pkgs; [
      fd
      ripgrep
      fzf
      zoxide
    ];
  };
  home.sessionVariables.LOCALE_ARCHIVE = "${pkgs.glibcLocales}/lib/locale/locale-archive";
  home.sessionVariables.LANG = "en_GB.UTF-8";
  xdg.configFile."bmrc-hpc/locale-archive".text = "${pkgs.glibcLocales}/lib/locale/locale-archive\n";
  manual.manpages.enable = false;
  manual.html.enable = false;
  manual.json.enable = false;
  systemd.user.enable = false;
  programs.atuin.settings.auto_sync = false;
  programs.micro.settings.truecolor = pkgs.lib.mkForce false;
  xdg.desktopEntries = pkgs.lib.mkForce { };
  xdg.configFile."bmrc-hpc/aliases".text = aliasInit;
  xdg.configFile."bmrc-hpc/bash-init".text = ''
    [[ $- == *i* ]] || return 0
    [[ ''${BMRC_HPC_INITIALIZED:-} != yes ]] || return 0
    BMRC_HPC_INITIALIZED=yes
    eval "$(starship init bash)"
    eval "$(fzf --bash)"
    eval "$(zoxide init bash)"
    eval "$(atuin init bash --disable-up-arrow)"
    source "''${XDG_CONFIG_HOME:-$HOME/.config}/bmrc-hpc/aliases"
  '';
  xdg.configFile."bmrc-hpc/zsh-init".text = ''
    [[ -o interactive ]] || return 0
    eval "$(starship init zsh)"
    eval "$(zoxide init zsh)"
    eval "$(atuin init zsh --disable-up-arrow)"
    source "''${XDG_CONFIG_HOME:-$HOME/.config}/bmrc-hpc/aliases"
  '';
  # Native tmux reads this explicitly; do not install tmux or replace ~/.tmux.conf.
  xdg.configFile."bmrc-hpc/tmux.conf".text = builtins.readFile ../terminal/tmux-bindings.conf + ''
    set -g mouse on
    set -g history-limit 10000
    set -g status-style "bg=${palette.base},fg=${palette.text}"
    set -g pane-active-border-style "fg=${palette.peach}"
    set -g pane-border-style "fg=${palette.surface1}"
    set -g window-status-current-style "fg=${palette.peach},bold"
  '';
}
