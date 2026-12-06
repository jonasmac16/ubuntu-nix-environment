{ pkgs, ... }:
{
  # AMO serves signed extensions; Firefox manages their updates.
  # Preserve the separately pinned Zotero connector policy in research.nix.
  programs.firefox.nativeMessagingHosts = [ pkgs.tridactyl-native ];

  programs.firefox.policies.Extensions.Install = [
    "https://addons.mozilla.org/firefox/downloads/latest/bitwarden-password-manager/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/consent-o-matic/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/darkreader/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/istilldontcareaboutcookies/latest.xpi"
    # Mozilla Add-ons lists Tridactyl under the slug tridactyl-vim.
    "https://addons.mozilla.org/firefox/downloads/latest/tridactyl-vim/latest.xpi"
    "https://addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi"
  ];

  xdg.configFile."tridactyl/tridactylrc".source = ./firefox/tridactylrc;
}
