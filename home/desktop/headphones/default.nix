{ ... }:
let
  devices = builtins.fromJSON (builtins.readFile ./devices.json);
  modules = import ./modules.nix { inherit devices; };
in
{
  # Only user configuration; the server, session manager and plugins are
  # provided by Kubuntu. An empty registry contributes no modules.
  xdg.configFile."pipewire/pipewire.conf.d/90-headphone-eq.conf".text = builtins.toJSON {
    "context.modules" = modules;
  };
}
