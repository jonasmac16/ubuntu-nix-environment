{
  config,
  lib,
  ...
}:
let
  cfg = config.desktop.firefox;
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
      programs.firefox.profiles.jonas = {
        id = 0;
        isDefault = true;
        path = cfg.profilePath;
        userChrome = ./firefox/userChrome.css;
        userContent = ./firefox/userContent.css;
        settings = cfg.preferences;
      };
    })
  ];
}
