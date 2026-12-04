{ config, lib, ... }:
let
  cfg = config.desktop.workspaces;
  profiles = import ./plasma-workspace-profiles.nix;
  applications = import ./plasma-workspace-applications.nix;
  profile = profiles.${cfg.profile};
  names = map (desktop: desktop.name) profile.desktops;
  assignedApps = lib.concatMap (desktop: desktop.apps) profile.desktops;
  classes = lib.concatMap (app: map lib.toLower applications.${app}) assignedApps;
  mkRule = index: desktop: app: {
    description = "Workspace: ${desktop.name} / ${app}";
    match = {
      window-class = {
        # Match resourceClass only; anchor and escape every alias. The
        # case-insensitive expression also covers XWayland class casing.
        value = "(?i)^(" + lib.concatMapStringsSep "|" lib.escapeRegex applications.${app} + ")$";
        type = "regex";
        match-whole = false;
      };
      window-types = [ "normal" ];
    };
    # KWin 6.6 uses a StringList of desktop IDs. One ID is serialized as
    # a string by the pinned plasma-manager window-rule module.
    apply.desktops = {
      value = "Desktop_${toString index}";
      apply = "initially";
    };
  };
  rules = lib.concatLists (
    lib.imap1 (index: desktop: map (mkRule index desktop) desktop.apps) profile.desktops
  );
in
{
  options.desktop.workspaces = {
    profile = lib.mkOption {
      type = lib.types.enum (builtins.attrNames profiles);
      default = "research";
      description = "Ordered KWin workspace assignment template.";
    };
    assignApplications = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "Assign new normal application windows to their template desktops.";
    };
  };

  config = {
    assertions = [
      {
        assertion = builtins.length names <= 10 && names != [ ];
        message = "Workspace templates must contain between one and ten desktops.";
      }
      {
        assertion = builtins.length names == builtins.length (lib.unique names);
        message = "Workspace names must be unique.";
      }
      {
        assertion = builtins.length assignedApps == builtins.length (lib.unique assignedApps);
        message = "Each application may belong to only one workspace.";
      }
      {
        assertion = lib.all (app: builtins.hasAttr app applications) assignedApps;
        message = "Workspace template contains an unknown application.";
      }
      {
        assertion = builtins.length classes == builtins.length (lib.unique classes);
        message = "Workspace application classes must be unique, ignoring case.";
      }
    ];

    programs.plasma = {
      kwin.effects.desktopSwitching.animation = "off";
      # The pinned kwin module generates Desktop_1 ... Desktop_N IDs.
      # Keep the desktop count and names in one place, not in shortcuts.
      kwin.virtualDesktops = {
        inherit names;
        inherit (profile) rows;
      };
      # Append after the existing Wofi rule. Assignment is independent of
      # Krohnkite layouts and does not prevent moving windows manually.
      window-rules = lib.mkAfter (lib.optionals cfg.assignApplications rules);
    };
  };
}
