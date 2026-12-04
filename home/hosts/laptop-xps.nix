{ ... }:

{
  imports = [
    ../laptop-power.nix
    ../applications/development.nix
    ../applications/imaging.nix
    ../applications/workflows.nix
  ];

  desktop.workspaces.profile = "research";

  # Keep the iGPU laptop profile separate for future hardware-specific settings.
}
