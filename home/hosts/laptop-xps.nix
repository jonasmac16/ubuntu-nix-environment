{ ... }:

{
  imports = [
    ../applications/development.nix
    ../applications/imaging.nix
  ];

  desktop.workspaces.profile = "research";

  # Keep the iGPU laptop profile separate for future hardware-specific settings.
}
