{ config, pkgs, ... }:
let
  # Official Mozilla-signed XPI, linked from zotero.org/download. Keep its
  # version and hash together; do not use a mutable "latest.xpi" URL.
  connector = pkgs.fetchurl {
    name = "zotero-connector-5.0.217.xpi";
    url = "https://www.zotero.org/download/connector/dl?browser=firefox&version=5.0.217";
    hash = "sha256-lF/XwOyO3VXC24NLL7JHEzPXMASUuWEtg/ky0lh3uDQ=";
  };
in
{
  imports = [
    ./addons.nix
    ./customization.nix
  ];

  programs.firefox = {
    enable = true;
    # The pinned nixGL helper forwards Home Manager's subsequent policy override.
    package = config.lib.nixGL.wrap pkgs.firefox;
    # Explicitly preserve the stateVersion 25.11 location. Changing this to
    # .config/mozilla/firefox requires migrating existing profiles first.
    configPath = ".mozilla/firefox";
    # No declarative profiles.ini: Firefox manages existing/new profiles.
    policies = {
      DisableAppUpdate = true; # The application is updated through flake.lock.
      Preferences."widget.use-xdg-desktop-portal.file-picker" = {
        Value = 1; # Use the configured KDE portal for file dialogs.
        Status = "default";
      };
      ExtensionSettings."zotero@chnm.gmu.edu" = {
        installation_mode = "normal_installed";
        install_url = "file://${connector}";
        updates_disabled = true; # Update the version/hash above explicitly.
      };
    };
  };

  # There is no programs.zotero module in the pinned Home Manager. Keep
  # Zotero's profile, database, attachments and sync credentials writable.
  # The pinned nixGL Mesa wrapper restores the bundled Gecko runtime's
  # hardware rendering on this non-NixOS host (verified on laptop-xps:
  # the unwrapped runtime had no GL maps or render node; the wrapped one
  # loads Mesa/GLVND and opens renderD128). The exact insecure-ESR
  # exception in flake.nix is untouched and the wrapper preserves the
  # package name/version it applies to.
  home.packages = [ (config.lib.nixGL.wrap pkgs.zotero) ];

  xdg.mimeApps = {
    enable = true;
    defaultApplications = {
      "text/html" = [ "firefox.desktop" ];
      "x-scheme-handler/http" = [ "firefox.desktop" ];
      "x-scheme-handler/https" = [ "firefox.desktop" ];
      "x-scheme-handler/zotero" = [ "zotero.desktop" ];
    };
  };
}
