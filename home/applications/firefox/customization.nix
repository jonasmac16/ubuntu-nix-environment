{
  config,
  lib,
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
      description = "Existing Firefox profile directory relative to ~/.mozilla/firefox, or null to leave profile registration unmanaged.";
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
      programs.firefox.policies.Preferences = lib.mapAttrs (_: value: {
        Value = value;
        Status = "default";
      }) cfg.preferences;
    }
    (lib.mkIf (cfg.profilePath != null) {
      # Manage only CSS files in the explicitly selected existing profile.
      # Do not generate profiles.ini or user.js.
      home.file = {
        ".mozilla/firefox/${cfg.profilePath}/chrome/userChrome.css".text =
          lib.concatStringsSep "\n" (
            map builtins.readFile [
              ./cascade/chrome/includes/cascade-layout.css
              ./cascade/chrome/includes/cascade-responsive.css
              ./cascade/chrome/includes/cascade-floating-panel.css
              ./cascade/chrome/includes/cascade-nav-bar.css
              ./cascade/chrome/includes/cascade-tabs.css
            ]
            ++ [ (themeCss ./userChrome.css) ]
          );
        ".mozilla/firefox/${cfg.profilePath}/chrome/userContent.css".text =
          builtins.replaceStrings [ "color-scheme: dark" ] [ "color-scheme: ${colorScheme}" ] (
            themeCss ./userContent.css
          );
      };
    })
  ];
}
