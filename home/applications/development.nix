{
  config,
  lib,
  pkgs,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  palette = (import ../desktop/catppuccin-palette.nix).${flavor};
  label = if flavor == "frappe" then "Frappé" else lib.toSentenceCase flavor;
  settings = import ./opencode-settings.nix;
in
{
  # Keep settings and extensions writable for Microsoft's Settings Sync.
  programs.vscode = {
    enable = true;
    # The pinned nixGL Mesa wrapper restores the GPU pipeline the unwrapped
    # Nix Electron build cannot initialize on this non-NixOS host (verified
    # on laptop-xps: unwrapped `code --status` reports every GPU feature
    # software and no GPU device; wrapped, ANGLE selects the Intel Lunar
    # Lake GPU via Mesa 26.3.1 as ACTIVE). The pinned module's factory uses
    # the package directly for the profile bins and the activation-time
    # extensions.json regeneration, both preserved by the wrapper.
    package = config.lib.nixGL.wrap pkgs.vscode;
    mutableExtensionsDir = true;
    profiles.default = {
      mutableUserSettings = true;
      extensions = [ pkgs.vscode-extensions.catppuccin.catppuccin-vsc ];
      userSettings = {
        "workbench.colorTheme" = "Catppuccin ${label}";
        "editor.fontFamily" = "FiraCode Nerd Font Mono, monospace";
        "terminal.integrated.fontFamily" = "FiraCode Nerd Font Mono";
      };
    };
  };
  programs.opencode = {
    enable = true;
    settings = settings // {
      agents = settings.agents // {
        plan = settings.agents.plan // {
          color = palette.mauve;
        };
        build = settings.agents.build // {
          color = palette.green;
        };
        build-heavy = settings.agents.build-heavy // {
          color = palette.peach;
        };
        build-fast = settings.agents.build-fast // {
          color = palette.teal;
        };
      };
    };
    cli.theme = {
      name = if flavor == "mocha" || flavor == "latte" then "catppuccin" else "catppuccin-${flavor}";
      mode = if flavor == "latte" then "light" else "dark";
    };
  };
}
