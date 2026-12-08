{ pkgs, ... }:
{
  # AMO serves signed extensions; Firefox manages their updates.
  # Preserve the separately pinned Zotero connector policy in default.nix.
  programs.firefox.nativeMessagingHosts = [ pkgs.tridactyl-native ];

  programs.firefox.policies.Extensions.Install = [
    "https://addons.mozilla.org/firefox/downloads/latest/bitwarden-password-manager/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/consent-o-matic/latest.xpi"
    # Mozilla Firefox Color is required by the official Catppuccin Firefox port.
    "https://addons.mozilla.org/firefox/downloads/latest/firefox-color/latest.xpi"
    # Mozilla-signed Stylus add-on (AMO slug: styl-us).
    "https://addons.mozilla.org/firefox/downloads/latest/styl-us/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/darkreader/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/istilldontcareaboutcookies/latest.xpi"
    # Mozilla Add-ons lists Tridactyl under the slug tridactyl-vim.
    "https://addons.mozilla.org/firefox/downloads/latest/tridactyl-vim/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi"
  ];

  # Import once through Stylus Manager > Manage > Import. Stylus owns its
  # IndexedDB, UUID mappings and installed-style database.
  xdg.configFile."stylus/import.json".source = ./stylus/import.json;

  xdg.configFile."tridactyl/tridactylrc".source = ./tridactylrc;
}
