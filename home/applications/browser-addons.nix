{ pkgs, ... }:
{
  # AMO serves signed extensions; Firefox manages their updates.
  # Preserve the separately pinned Zotero connector policy in research.nix.
  programs.firefox.nativeMessagingHosts = [ pkgs.tridactyl-native ];

  programs.firefox.policies.Extensions.Install = map (slug:
    "https://addons.mozilla.org/firefox/downloads/latest/${slug}/latest.xpi"
  ) [
    "bitwarden-password-manager"
    "consent-o-matic"
    "darkreader"
    "istilldontcareaboutcookies"
    "tridactyl"
    "ublock-origin"
  ];

  xdg.configFile."tridactyl/tridactylrc".source = ./firefox/tridactylrc;
}
