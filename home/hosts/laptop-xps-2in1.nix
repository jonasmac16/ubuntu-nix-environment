{ ... }:

{
  imports = [ ../profiles/laptop.nix ];

  desktop.workspaces.profile = "minimal";

  # Hardware: Dell XPS 13 7390 2-in-1 with integrated graphics.
  # Touchscreen and tablet behavior will be added as a host-specific system/user module.
}
