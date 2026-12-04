{ pkgs, ... }:
{
  # Use Microsoft's build, leaving extensions and settings writable for Sync.
  home.packages = [ pkgs.vscode ];
  programs.opencode = {
    enable = true;
    settings = builtins.fromJSON (builtins.readFile ./opencode.json);
  };
}
