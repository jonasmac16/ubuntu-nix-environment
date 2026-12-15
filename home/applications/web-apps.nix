{ config, pkgs, ... }:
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
        # Open other out-of-scope links in the system default browser.
        "firefoxpwa.openOutOfScopeInDefaultBrowser" = {
          Value = true;
          Status = "locked";
        };
        # Keep the common Google and Microsoft identity providers inside PWAs.
        # FirefoxPWA expects a comma-separated host list.
        "firefoxpwa.allowedDomains" = {
          Value = "accounts.google.com,login.microsoftonline.com";
          Status = "locked";
        };
      };
      ExtensionSettings = {
        # The PWA runtime is separate from the regular Firefox.
        # Mozilla-signed Stylus (AMO slug: styl-us).
        "{7a7a4a92-a2a0-41d1-9fd7-1e92480d612d}" = {
          installation_mode = "force_installed";
          install_url = "https://addons.mozilla.org/firefox/downloads/latest/styl-us/latest.xpi";
        };
        "addon@darkreader.org" = {
          installation_mode = "force_installed";
          install_url = "https://addons.mozilla.org/firefox/downloads/latest/darkreader/latest.xpi";
        };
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

      # Apply the pinned FirefoxPWA toolbar patch from a standalone script.
      python3 ${./patch-firefoxpwa-toolbar.py} "$out/share/firefoxpwa/userchrome/profile/chrome/pwa/content/browser.sys.mjs"
    '';
  });
in
{
  programs.firefoxpwa = {
    enable = true;
    # The selected embedded Firefox inherits the CLI's graphics environment.
    # Preserve the existing runtime selection and package customizations.
    package = config.lib.nixGL.wrap (pkgs.wrapFirefox pwaRuntime { });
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
          desktopEntry.categories = [
            "Science"
            "Graphics"
          ];
        };
      };
    };
  };
}
