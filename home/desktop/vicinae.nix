{
  config,
  lib,
  pkgs,
  vicinaePackage,
  vicinaeExtensions,
  ...
}:
let
  palette = import ./catppuccin-palette.nix;
  flavor = config.desktop.theme.catppuccin.flavor;
  selectedTheme = "catppuccin-${flavor}";
  extensionProvider = "@bl4zee1g/${vicinaeExtensions.bitwarden.name}";
  socket = "/home/jonas/.bitwarden-ssh-agent.sock";
  mkTheme = name: colors: {
    meta = {
      version = 1;
      name = "Catppuccin ${name}";
      description = "Uses the repository's shared Catppuccin ${name} palette.";
      variant = if name == "latte" then "light" else "dark";
      inherits = if name == "latte" then "vicinae-light" else "vicinae-dark";
    };
    colors.core = {
      background = colors.base;
      foreground = colors.text;
      secondary_background = colors.mantle;
      border = colors.surface0;
      accent = colors.peach;
    };
    colors.accents = {
      blue = colors.blue;
      green = colors.green;
      magenta = colors.pink;
      orange = colors.peach;
      purple = colors.mauve;
      red = colors.red;
      yellow = colors.yellow;
      cyan = colors.teal;
    };
  };
in
{
  home.packages = [ pkgs.rbw ];

  # Vicinae is an independent user application. It runs with its own Nix
  # application closure; no Qt/KDE runtime paths or plugins are exported to
  # Kubuntu's Plasma processes.
  programs.vicinae = {
    enable = true;
    # Use Kubuntu's host Mesa/OpenGL stack through the repository's existing
    # application-local NixGL wrapper; do not change Plasma's graphics runtime.
    package = config.lib.nixGL.wrap vicinaePackage;
    enableFirefoxIntegration = false;
    enableChromeIntegration = false;
    systemd = {
      enable = true;
      autoStart = true;
      target = "graphical-session.target";
      environment = {
        SSH_AUTH_SOCK = socket;
        VICINAE_WL_COPY = "${pkgs.wl-clipboard}/bin/wl-copy";
      };
    };
    extensions = [ vicinaeExtensions.bitwarden ];
    themes = lib.mapAttrs' (
      name: colors: lib.nameValuePair ("catppuccin-" + name) (mkTheme name colors)
    ) palette;
    settings = {
      theme.light = {
        name = selectedTheme;
        icon_theme = "default";
      };
      theme.dark = {
        name = selectedTheme;
        icon_theme = "default";
      };
      font.normal = {
        family = "FiraCode Nerd Font Mono";
        size = 12;
      };
      escape_key_behavior = "close_window";
      close_on_focus_loss = true;
      # Vicinae documents that close_on_focus_loss is ineffective with the
      # default exclusive layer-shell keyboard interactivity.
      launcher_window = {
        opacity = 0.98;
        layer_shell.keyboard_interactivity = "on_demand";
      };
      providers."${extensionProvider}".preferences.rbwPath = "${pkgs.rbw}/bin/rbw";
      # The Wayland sensitive MIME hint is also recognized by Vicinae's own
      # clipboard service, which should not retain password-marked selections.
      providers.clipboard.preferences.ignorePasswords = true;
    };
  };

  # environment.d feeds systemd --user and login sessions.
  xdg.configFile."environment.d/10-bitwarden-ssh-agent.conf".text = "SSH_AUTH_SOCK=${socket}\n";

  # Plasma sources ~/.config/plasma-workspace/env/*.sh at login. Import the
  # value into D-Bus and systemd user activation without starting Bitwarden
  # itself or introducing a circular dependency on the not-yet-created socket.
  xdg.configFile."plasma-workspace/env/bitwarden-ssh-agent.sh" = {
    executable = true;
    text = ''
      export SSH_AUTH_SOCK="${socket}"
      if [ -x /usr/bin/dbus-update-activation-environment ]; then
        /usr/bin/dbus-update-activation-environment --systemd SSH_AUTH_SOCK >/dev/null 2>&1 || true
      fi
      if [ -x /usr/bin/systemctl ]; then
        /usr/bin/systemctl --user import-environment SSH_AUTH_SOCK >/dev/null 2>&1 || true
      fi
    '';
  };

  home.sessionVariables.SSH_AUTH_SOCK = socket;
}
