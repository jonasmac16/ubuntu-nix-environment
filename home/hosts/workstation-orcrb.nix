{ ... }:

{
  imports = [
    ../applications/development.nix
    ../applications/imaging.nix
    ../applications/workflows.nix
  ];

  desktop.workspaces.profile = "research";

  # Hardware: Intel CPU with an NVIDIA RTX 5060 Ti.
  # Displays connect to Intel; NVIDIA is compute-only. Mesa drives Plasma.
  # Select the Ubuntu NVIDIA compute driver after inspecting the target hardware.
}
