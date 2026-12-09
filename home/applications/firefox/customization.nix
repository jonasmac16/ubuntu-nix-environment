{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.desktop.firefox;
  flavor = config.desktop.theme.catppuccin.flavor;
  palettes = import ../../desktop/catppuccin-palette.nix;
  palette = palettes.${flavor};
  colorNames = [
    "base"
    "mantle"
    "surface0"
    "surface1"
    "surface2"
    "text"
    "peach"
  ];
  themeCss =
    file:
    builtins.replaceStrings (map (name: palettes.mocha.${name}) colorNames) (map (
      name: palette.${name}
    ) colorNames) (builtins.readFile file);
  colorScheme = if flavor == "latte" then "light" else "dark";
in
{
  options.desktop.firefox = {
    profilePath = lib.mkOption {
      type = lib.types.nullOr lib.types.str;
      default = null;
      description = "Existing Firefox profile directory relative to ~/.mozilla/firefox, or null to discover the existing default at activation.";
    };
    cascade.enable = lib.mkEnableOption "automatic Cascade CSS linking" // {
      default = true;
    };
    preferences = lib.mkOption {
      type = lib.types.attrsOf (
        lib.types.oneOf [
          lib.types.bool
          lib.types.int
          lib.types.str
        ]
      );
      default = { };
      description = "Firefox preferences applied as changeable enterprise-policy defaults.";
    };
  };

  config = lib.mkMerge [
    {
      desktop.firefox.preferences = {
        "toolkit.legacyUserProfileCustomizations.stylesheets" = true;
        # Keep Firefox open when its final tab is closed.
        "browser.tabs.closeWindowWithLastTab" = false;
        # Use Bitwarden rather than Firefox built-in password storage.
        "signon.rememberSignons" = false;
      };
      programs.firefox.policies.NewTabPage = false;
      programs.firefox.policies.Homepage = {
        URL = "about:blank";
        Locked = true;
        StartPage = "homepage-locked";
      };
      # History includes download history; Cookies includes offline site storage.
      programs.firefox.policies.SanitizeOnShutdown = {
        Cache = true;
        Cookies = true;
        FormData = true;
        History = true;
        Sessions = true;
        SiteSettings = false;
        Locked = true;
      };
      programs.firefox.policies.Preferences = lib.mapAttrs (_: value: {
        Value = value;
        Status = "default";
      }) cfg.preferences;
    }
    (lib.mkIf cfg.cascade.enable {
      # Manage only CSS files in the explicitly selected existing profile.
      # Do not generate profiles.ini or user.js.
      xdg.configFile = {
        "firefox-cascade/userChrome.css".text = lib.concatStringsSep "\n" (
          map builtins.readFile [
            ./cascade/chrome/includes/cascade-layout.css
            ./cascade/chrome/includes/cascade-responsive.css
            ./cascade/chrome/includes/cascade-floating-panel.css
            ./cascade/chrome/includes/cascade-nav-bar.css
            ./cascade/chrome/includes/cascade-tabs.css
          ]
          ++ [ (themeCss ./userChrome.css) ]
        );
        "firefox-cascade/userContent.css".text =
          builtins.replaceStrings [ "color-scheme: dark" ] [ "color-scheme: ${colorScheme}" ]
            (themeCss ./userContent.css);
      };
    })
    {
      home.activation.firefoxCascade = lib.hm.dag.entryAfter [ "linkGeneration" ] ''
        run ${pkgs.python3}/bin/python3 ${./cascade/install.py} \
          --root "$HOME/.mozilla/firefox" \
          --source ${lib.escapeShellArg "${config.xdg.configHome}/firefox-cascade"} \
          ${
            lib.optionalString (cfg.profilePath != null) "--profile ${lib.escapeShellArg cfg.profilePath}"
          } \
          ${lib.optionalString (!cfg.cascade.enable) "--remove"}
      '';
    }
  ];
}
