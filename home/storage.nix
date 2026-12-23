{
  config,
  lib,
  pkgs,
  hostname,
  ...
}:
let
  manifest = config.unifiedStorage.manifest;
  locations = manifest.locations;
  names = builtins.attrNames locations;
  personalHosts = [
    "workstation-orcrb"
    "laptop-xps"
    "laptop-xps-2in1"
  ];
  forHost = backend: backend.hosts == "all-personal" || builtins.elem hostname backend.hosts;
  selected = builtins.filter forHost locations.OneDrive.backends;
  validName = name: builtins.match "[A-Za-z][A-Za-z0-9_-]{0,63}" name != null;
  validHosts =
    scope:
    scope == "all-personal"
    || (
      builtins.isList scope
      && scope != [ ]
      && builtins.all (host: builtins.elem host personalHosts) scope
    );
  validOneDriveBackend =
    backend: backend.kind == "sync" && backend.client == "onedrive" && validHosts backend.hosts;
  oneDriveConfigured =
    assert lib.assertMsg (builtins.length selected <= 1) "Overlapping OneDrive host assignments";
    builtins.any (backend: backend.kind == "sync" && backend.client == "onedrive") selected;
  manifestFile = pkgs.writeText "storage-locations.json" (builtins.toJSON manifest);
  commandArgs = lib.escapeShellArgs [
    "--manifest"
    (toString manifestFile)
    "--host"
    hostname
    "--home"
    config.home.homeDirectory
  ];
  storageCommand = pkgs.writeShellScriptBin "storage" ''
    exec ${pkgs.python3}/bin/python3 -B ${../storage}/status.py ${commandArgs} "$@"
  '';
  migrationArgs = lib.escapeShellArgs [
    hostname
    config.home.homeDirectory
    "${config.xdg.stateHome}/unified-storage/onedrive-migration-approved"
    "${config.xdg.configHome}/onedrive/config"
    (toString config.xdg.configFile."onedrive/config".source)
  ];
  excludedNames = builtins.filter (name: locations.${name}.backupExclude) names;
  exclusions = map (name: "Storage/${name}") excludedNames;
in
{
  options.unifiedStorage.manifest = lib.mkOption {
    type = lib.types.attrs;
    default = builtins.fromJSON (builtins.readFile ../storage/locations.json);
    internal = true;
    description = "Public storage manifest; override only in synthetic evaluation tests.";
  };

  config = {
    assertions = [
      {
        assertion = manifest.version == 1 && builtins.elem hostname personalHosts;
        message = "Unsupported storage manifest version or host";
      }
      {
        assertion = locations.Backup.backupExclude && builtins.all validName names;
        message = "Invalid storage name or Backup exclusion";
      }
      {
        assertion = builtins.all validOneDriveBackend locations.OneDrive.backends;
        message = "Invalid OneDrive backend";
      }
    ];

    # The existing package declaration remains in productivity.nix. The
    # native Home Manager module generates only the config, never tokens,
    # database, or a monitor service. Unconfigured hosts retain local state.
    programs.onedrive.settings = lib.mkIf oneDriveConfigured {
      sync_dir = "${config.home.homeDirectory}/Storage/OneDrive";
      resync = "false";
      resync_auth = "false";
    };

    home.activation = lib.mkIf oneDriveConfigured {
      checkStorageOneDriveMigration = lib.hm.dag.entryBefore [
        "checkLinkTargets"
        "writeBoundary"
      ] ''
        ${pkgs.python3}/bin/python3 -B ${../storage/onedrive_guard.py} ${migrationArgs}
      '';
    };

    home.packages = [ storageCommand ];

    # Pure manifest projection; no traversal of mountpoints or backup job.
    xdg.dataFile."unified-storage/backup-exclusions.json".text = builtins.toJSON {
      version = 1;
      relativeTo = "home";
      paths = exclusions;
    };
  };
}
