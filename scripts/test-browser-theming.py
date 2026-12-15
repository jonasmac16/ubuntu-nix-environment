"""Regression tests for the owner-supplied Stylus export and browser policies."""

import hashlib
import json
from pathlib import Path

repo = Path(__file__).resolve().parent.parent

stylus_path = repo / "home/applications/firefox/stylus/import.json"
stylus_bytes = stylus_path.read_bytes()
stylus_blob = hashlib.sha1(
    f"blob {len(stylus_bytes)}".encode() + bytes([0]) + stylus_bytes
).hexdigest()
assert stylus_blob == "833811c52c25cf5c1b72b96820f7b2d455812afc"
payload = json.loads(stylus_bytes)
assert isinstance(payload, list) and len(payload) == 137
settings = payload[0]["settings"]
assert settings["updateInterval"] == 24
assert settings["updateOnlyEnabled"] is True
assert settings["patchCsp"] is True

styles = payload[1:]
assert len(styles) == 136
assert all(style.get("enabled") is True for style in styles)
namespaces = [style["usercssData"]["namespace"] for style in styles]
assert len(namespaces) == len(set(namespaces)) == 136
for style in styles:
    metadata = style["usercssData"]
    assert metadata["author"] == "Catppuccin"
    assert metadata["license"] == "MIT"
    assert metadata["vars"]["lightFlavor"]["value"] == "latte"
    assert metadata["vars"]["darkFlavor"]["value"] == "mocha"
    assert metadata["vars"]["accentColor"]["value"] == "peach"
    assert metadata["updateURL"].startswith(
        "https://github.com/catppuccin/userstyles/raw/main/styles/"
    )
    assert metadata["namespace"].startswith(
        "github.com/catppuccin/userstyles/styles/"
    )
    assert style["sourceCode"].startswith("/* ==UserStyle==")

firefox_addons = (repo / "home/applications/firefox/addons.nix").read_text()
assert "https://addons.mozilla.org/firefox/downloads/latest/styl-us/latest.xpi" in firefox_addons
assert "https://addons.mozilla.org/firefox/downloads/latest/firefox-color/latest.xpi" in firefox_addons
for existing in [
    "bitwarden-password-manager",
    "consent-o-matic",
    "darkreader",
    "istilldontcareaboutcookies",
    "tridactyl-vim",
    "ublock-origin",
]:
    assert existing in firefox_addons, existing

pwa = (repo / "home/applications/web-apps.nix").read_text()
# Match each nested preference block independently. Splitting the entire
# Preferences attribute at the first "};" truncates it at the first child.
import re

pwa_preference_expectations = {
    "firefoxpwa.openOutOfScopeInDefaultBrowser": "Value = true;",
    "firefoxpwa.allowedDomains": (
        'Value = "accounts.google.com,login.microsoftonline.com";'
    ),
}
for preference, expected_value in pwa_preference_expectations.items():
    match = re.search(
        rf'"{re.escape(preference)}"\\s*=\\s*\\{{(.*?)^\\s*\\}};',
        pwa,
        flags=re.MULTILINE | re.DOTALL,
    )
    assert match is not None, preference
    block = match.group(1)
    assert expected_value in block, preference
    assert 'Status = "locked";' in block, preference

pwa_extensions = {
    "{7a7a4a92-a2a0-41d1-9fd7-1e92480d612d}": "styl-us",
    "addon@darkreader.org": "darkreader",
    "uBlock0@raymondhill.net": "ublock-origin",
    "{446900e4-71c2-419f-a6a7-df9c091e268b}": "bitwarden-password-manager",
    "tridactyl.vim@cmcaine.co.uk": "tridactyl-vim",
}
for extension_id, amo_slug in pwa_extensions.items():
    entry_start = pwa.index(f'"{extension_id}" = {{')
    entry_end = pwa.index("\n        };", entry_start)
    entry = pwa[entry_start:entry_end]
    assert 'installation_mode = "force_installed";' in entry, extension_id
    assert (
        f'install_url = "https://addons.mozilla.org/firefox/downloads/latest/{amo_slug}/latest.xpi";'
        in entry
    ), extension_id

pwa_sites = {
    "Microsoft Teams": "https://teams.microsoft.com/",
    "Oxford Outlook": "https://outlook.office.com/mail/",
    "ACMT SharePoint": "https://unioxfordnexus.sharepoint.com/sites/Oncology-Gordon-WeeksFisherTeam",
    "ChatGPT": "https://chatgpt.com/",
    "Oxford OneDrive": "https://unioxfordnexus-my.sharepoint.com/",
    "BioRender": "https://app.biorender.com/user/signin",
}
for name, url in pwa_sites.items():
    assert f'name = "{name}";' in pwa, name
    assert f'url = "{url}";' in pwa, name
for site_id in [
    "01J00000000000000000000001",
    "01J00000000000000000000002",
    "01J00000000000000000000003",
    "01J00000000000000000000004",
    "01J00000000000000000000005",
    "01J00000000000000000000006",
]:
    assert site_id in pwa, site_id

firefox = (repo / "home/applications/firefox/default.nix").read_text()
assert ".mozilla/firefox" in firefox
assert "zotero" in firefox.lower()
assert "profilePath" not in firefox

customization = (repo / "home/applications/firefox/customization.nix").read_text()
assert "programs.firefox.profiles" not in customization
assert "home.activation.firefoxCascade" in customization
assert "cfg.profilePath != null" in customization
assert "cascade-colours.css" not in customization
assert "programs.firefox.policies.NewTabPage = false;" in customization
homepage = customization.split("programs.firefox.policies.Homepage = {", 1)[1].split("};", 1)[0]
assert 'URL = "about:blank";' in homepage
assert 'StartPage = "homepage-locked";' in homepage
assert "Locked = true;" in homepage
sanitize = customization.split("programs.firefox.policies.SanitizeOnShutdown = {", 1)[1].split("};", 1)[0]
for field in ["Cache", "Cookies", "FormData", "History", "Sessions", "Locked"]:
    assert f"{field} = true;" in sanitize
assert "SiteSettings = false;" in sanitize
assert "SanitizeOnShutdown" not in pwa
assert '"browser.newtabpage.enabled"' not in customization
assert '"browser.startup.homepage"' not in customization
cascade = repo / "home/applications/firefox/cascade"
for line in (cascade / "UPSTREAM-SHA1SUMS").read_text().splitlines():
    expected, path = line.split("  ", 1)
    data = (cascade / path).read_bytes()
    assert hashlib.sha1(f"blob {len(data)}".encode() + bytes([0]) + data).hexdigest() == expected, path

user_content = (repo / "home/applications/firefox/userContent.css").read_text()
assert not user_content.split("*/", 1)[1].strip()
assert "pkgs.tridactyl-native" in firefox_addons
assert 'xdg.configFile."tridactyl/tridactylrc".source = ./tridactylrc;' in firefox_addons
rc = (repo / "home/applications/firefox/tridactylrc").read_text()
assert "set newtab about:blank" in rc.splitlines()
for legacy in ["catppuccin-palette", "themeCss", "colorScheme", "replaceStrings"]:
    assert legacy not in customization
assert "builtins.readFile ./userChrome.css" in customization
assert "builtins.readFile ./userContent.css" in customization
assert "toolkit.legacyUserProfileCustomizations.stylesheets" in customization
user_chrome = (repo / "home/applications/firefox/userChrome.css").read_text()
assert "--show-tab-close-button-hover: none;" in user_chrome
assert "--uc-show-all-tabs-button: none;" in user_chrome
assert "#back-button,\n#forward-button" in user_chrome
assert "#identity-permission-box {" not in user_chrome
assert "#identity-box.extensionPage {" not in user_chrome
assert "#fab387" not in user_chrome
assert "--ctp-peach" not in user_chrome
assert '#urlbar[focused="true"]' not in user_chrome
assert '.tabbrowser-tab[visuallyselected="true"] .tab-label' not in user_chrome
assert "--uc-darken-toolbar: 0;" in user_chrome
assert "--uc-highlight-colour: var(--lwt-selected-tab-background-color, var(--toolbar-bgcolor));" in user_chrome

# The manual Teams fix is scoped to one domain and retains the tested rules.
teams_fix = (
    repo / "home/applications/firefox/dark-reader/teams-dynamic-fix.txt"
).read_text(encoding="utf-8")
assert teams_fix.splitlines()[:3] == ["teams.microsoft.com", "", "CSS"]
for rule in [
    ".fui-FluentProvider",
    "--darkreader-text--colorNeutralForeground1: #cdd6f4",
    "--darkreader-text--colorNeutralForeground2BrandHover: #fab387",
    'button[data-testid="team-name"]:hover',
    'button[aria-pressed="true"][data-is-launch-tile="true"]',
    'svg path:not([fill="none"])',
    "fill: currentColor !important",
    "input[placeholder]::placeholder",
    "color: #a6adc8 !important",
    "background-color: #585b70 !important",
]:
    assert rule in teams_fix, rule

print("Stylus export integrity, Firefox and FirefoxPWA AMO policies, profile separation and all PWA sites passed.")
