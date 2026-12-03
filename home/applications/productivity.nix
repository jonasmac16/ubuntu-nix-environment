{ pkgs, ... }:
{
  home.packages = with pkgs; [
    bitwarden-desktop
    bitwarden-cli
    obsidian
    onedrive
    pdfpc
    yed
  ];

  # The pinned yEd package provides a launcher but no desktop entry.
  xdg.desktopEntries.yed = {
    name = "yEd Graph Editor";
    exec = "${pkgs.yed}/bin/yed";
    categories = [ "Graphics" "Office" ];
    terminal = false;
  };
}
