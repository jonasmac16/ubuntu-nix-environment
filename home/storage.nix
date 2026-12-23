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
  personalHosts = [
    "workstation-orcrb"
    "laptop-xps"
    "laptop-xps-2in1"
  ];
  selected = lib.filter (
    backend: backend.hosts == "all-personal" || builtins.elem hostname backend.hosts
  ) locations.OneDrive.backends;
  oneDriveConfigured =
    assert lib.assertMsg (builtins.length selected <= 1) "Overlapping OneDrive host assignments";
    builtins.any (backend: backend.kind == "sync" && backend.client == "onedrive") selected;
  manifestFile = pkgs.writeText "storage-locations.json" (builtins.toJSON manifest);
  storageCommand = pkgs.writeShellScriptBin "storage" ''
    exec ${pkgs.python3}/bin/python3 -B ${../storage}/status.py ${lib.escapeShellArgs [
      "--manifest"
      (toString manifestFile)
      "--host"
      hostname
      "--home"
      config.home.homeDirectory
    ]} "$@"
  '';
  exclusions = map (name: "Storage/${name}") (
    builtins.filter (name: locations.${name}.backupExclude) (builtins.attrNames locations)
  );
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
        assertion = locations.Backup.backupExclude && builtins.all (
          name: builtins.match "[A-Za-z][A-Za-z0-9_-]{0,63}" name != null
        ) (builtins.attrNames locations);
        message = "Invalid storage name or Backup exclusion";
      }
      {
        assertion = builtins.all (
          backend:
          backend.kind == "sync"
          && backend.client == "onedrive"
          && (
            backend.hosts == "all-personal"
            || (
              builtins.isList backend.hosts
              && backend.hosts != [ ]
              && builtins.all (host: builtins.elem host personalHosts) backend.hosts
            )
          )
        ) locations.OneDrive.backends;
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
      checkStorageOneDriveMigration = lib.hm.dag.entryBefore [ "checkLinkTargets" "writeBoundary" ] ''
        ${pkgs.python3}/bin/python3 -B ${../storage/onedrive_guard.py} ${lib.escapeShellArgs [
          hostname
          config.home.homeDirectory
          "${config.xdg.stateHome}/unified-storage/onedrive-migration-approved"
          "${config.xdg.configHome}/onedrive/config"
          (toString config.xdg.configFile."onedrive/config".source)
        ]}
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
