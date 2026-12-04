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
lines = path.read_text().splitlines(keepends=True)

gate_matches = [
    index for index, line in enumerate(lines)
    if line.strip().startswith("if (!xPref.get(ChromeLoader.PREF_ENABLE_HIDING_ICON_BAR))")
]
if len(gate_matches) != 1:
    raise SystemExit(
        f"Expected one FirefoxPWA toolbar preference gate, found {len(gate_matches)}; "
        "review the pinned upstream source."
    )
gate_index = gate_matches[0]
lines[gate_index] = "    // Managed by Home Manager: always hide standalone PWA toolbar.\\n"

visibility_matches = [
    index for index, line in enumerate(lines)
    if line.lstrip().startswith("let shownByDefault =")
]
if len(visibility_matches) != 1:
    raise SystemExit(
        f"Expected one FirefoxPWA toolbar visibility setting, found {len(visibility_matches)}; "
        "review the pinned upstream source."
    )
visibility_index = visibility_matches[0]
if visibility_index < 2:
    raise SystemExit("FirefoxPWA toolbar startup block is shorter than expected.")
lines[visibility_index - 2:visibility_index + 1] = [
    "    Services.xulStore.setValue(window.document.documentURI, iconBar.id, 'collapsed', 'true');\\n",
    "    let shownByDefault = false;\\n",
]
path.write_text("".join(lines))
PY    '';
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
