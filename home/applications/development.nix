{ pkgs, ... }:
{
  # Use Microsoft's build, leaving extensions and settings writable for Sync.
  home.packages = [ pkgs.vscode ];
  programs.opencode = {
    enable = true;
    settings = {
      "$schema" = "https://opencode.ai/config.json";
      autoupdate = false;
    };
  };
}
