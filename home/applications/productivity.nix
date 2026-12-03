{ pkgs, ... }:
{
  home.packages = with pkgs; [
    bitwarden-desktop
    bitwarden-cli
    obsidian
    onedrive
    pdfpc
  ];
}
