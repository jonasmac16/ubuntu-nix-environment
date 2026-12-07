{ pkgs, ... }:
{
  home.packages = with pkgs; [
    bitwarden-desktop
    bitwarden-cli
    gimp
    inkscape
    pdfpc
    yed
  ];

  programs.obsidian.enable = true;
  programs.onedrive.enable = true;

  # The pinned yEd package provides a launcher but no desktop entry.
  xdg.desktopEntries.yed = {
    name = "yEd Graph Editor";
    exec = "${pkgs.yed}/bin/yed";
    categories = [
      "Graphics"
      "Office"
    ];
    terminal = false;
  };
}
