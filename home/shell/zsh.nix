{ lib, ... }:
{
  programs.bash.enable = true;
  programs.zsh = {
    enable = true;
    package = null;
    enableCompletion = true;
    autosuggestion.enable = true;
    syntaxHighlighting.enable = true;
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
}
