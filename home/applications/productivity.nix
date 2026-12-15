{
  config,
  pkgs,
  ...
}:
{
  home.packages = with pkgs; [
    bitwarden-desktop
    bitwarden-cli
    gimp
    inkscape
    pdfpc
    yed
  ];

  # The pinned nixGL Mesa wrapper restores Electron's GPU rendering for the
  # native module's package (verified on laptop-xps: unwrapped Obsidian fails
  # EGL initialization, exits its GPU process and falls back to software;
  # wrapped, it loads Mesa 26.3.1 and drives renderD128). The module, its
  # writable vault/settings state and the bundled obsidian-cli stay intact;
  # the wrapper wraps every bin entry of the one package, so no duplicate
  # installation is created.
  programs.obsidian = {
    enable = true;
    package = config.lib.nixGL.wrap pkgs.obsidian;
  };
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
