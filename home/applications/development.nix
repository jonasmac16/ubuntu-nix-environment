{ pkgs, ... }:
{
  # Use Microsoft's build, leaving extensions and settings writable for Sync.
  programs.vscode = {
    enable = true;
    package = pkgs.vscode;
    mutableExtensionsDir = true;
  };
  programs.opencode = {
    enable = true;
    settings = builtins.fromJSON (builtins.readFile ./opencode.json);
  };
}
