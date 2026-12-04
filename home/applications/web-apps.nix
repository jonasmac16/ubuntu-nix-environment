{ pkgs, ... }:
let
  # The pinned Nixpkgs FirefoxPWA package embeds a separate immutable
  # Firefox runtime. Regular Firefox enterprise policies do not reach it.
  pwaPolicies = {
    policies = {
      Preferences = {
        "firefoxpwa.enableHidingIconBar" = {
          Value = true;
          Status = "locked";
        };
      };
      ExtensionSettings = {
        "uBlock0@raymondhill.net" = {
          installation_mode = "force_installed";
          install_url = "https://addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi";
        };
        "{446900e4-71c2-419f-a6a7-df9c091e268b}" = {
          installation_mode = "force_installed";
          install_url = "https://addons.mozilla.org/firefox/downloads/latest/bitwarden-password-manager/latest.xpi";
        };
        "tridactyl.vim@cmcaine.co.uk" = {
          installation_mode = "force_installed";
          install_url = "https://addons.mozilla.org/firefox/downloads/latest/tridactyl-vim/latest.xpi";
        };
      };
    };
  };
  policyFile = pkgs.writeText "firefoxpwa-policies.json" (builtins.toJSON pwaPolicies);
  pwaRuntime = pkgs.firefoxpwa-unwrapped.overrideAttrs (old: {
    nativeBuildInputs = (old.nativeBuildInputs or [ ]) ++ [ pkgs.python3 ];
    postInstall = old.postInstall + ''
      distribution="$out/share/firefoxpwa/runtime/distribution"
      mkdir -p "$distribution"
      if [ -f "$distribution/policies.json" ]; then
        ${pkgs.jq}/bin/jq -s '.[0] * .[1]' "$distribution/policies.json" "${policyFile}" > "$distribution/policies.json.new"
        mv "$distribution/policies.json.new" "$distribution/policies.json"
      else
        cp "${policyFile}" "$distribution/policies.json"
      fi

      # Start the shared PWA profile with the icon bar hidden. FirefoxPWA's
      # Ctrl+Alt toggle remains available. Fail if pinned upstream code moves.
      python3 - "$out/share/firefoxpwa/userchrome/profile/chrome/pwa/content/browser.sys.mjs" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
source = path.read_text()
gate = "    if (!xPref.get(ChromeLoader.PREF_ENABLE_HIDING_ICON_BAR)) return;\\n"
default = "    let shownByDefault = !collapsedSet || !(collapsedValue === 'true' || collapsedValue === '');\\n"
forced = (
    "    Services.xulStore.setValue(window.document.documentURI, iconBar.id, 'collapsed', 'true');\\n"
    "    let shownByDefault = false;\\n"
)
if source.count(gate) != 1 or source.count(default) != 1:
    raise SystemExit("FirefoxPWA icon-bar code changed; review pinned upstream source before updating.")
source = source.replace(gate, "    // Managed by Home Manager: always hide the standalone PWA toolbar.\\n")
source = source.replace(default, forced)
path.write_text(source)
PY
    '';
  });
in
{
  programs.firefoxpwa = {
    enable = true;
    package = pkgs.wrapFirefox pwaRuntime { };
    profiles."01J00000000000000000000000" = {
      name = "Web applications";
      sites = {
        "01J00000000000000000000001" = {
          name = "Microsoft Teams";
          url = "https://teams.microsoft.com/";
          desktopEntry.icon = ./icons/microsoft-teams.svg;
        };
        "01J00000000000000000000002" = {
          name = "Oxford Outlook";
          url = "https://outlook.office.com/mail/";
          desktopEntry.icon = ./icons/microsoft-outlook.svg;
        };
        "01J00000000000000000000003" = {
          name = "ACMT SharePoint";
          url = "https://unioxfordnexus.sharepoint.com/sites/Oncology-Gordon-WeeksFisherTeam";
          desktopEntry.icon = ./icons/microsoft-sharepoint.svg;
        };
        "01J00000000000000000000004" = {
          name = "ChatGPT";
          url = "https://chatgpt.com/";
          desktopEntry.icon = ./icons/chatgpt.svg;
        };
        "01J00000000000000000000005" = {
          name = "Oxford OneDrive";
          url = "https://unioxfordnexus-my.sharepoint.com/";
          desktopEntry.icon = ./icons/microsoft-onedrive.svg;
        };
        "01J00000000000000000000006" = {
          name = "BioRender";
          url = "https://app.biorender.com/user/signin";
          desktopEntry.icon = ./icons/biorender.svg;
          desktopEntry.categories = [ "Science" "Graphics" ];
        };
      };
    };
  };
}
