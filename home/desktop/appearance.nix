{ lib, pkgs, ... }:
let
  # 1. Fetch the wallpaper from an online source
  wallpaper = pkgs.fetchurl {
    url = "https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg";
    hash = "sha256-WBckmZfFnLGWpKTk3ln9NDVWEB+EQ6/ufWtCS7RU21M=";
  };

  # 2. Apply a Gaussian blur at build time using ImageMagick
  blurredWallpaper =
    pkgs.runCommand "blurred-lockscreen-wallpaper.png"
      {
        nativeBuildInputs = [ pkgs.imagemagick ];
      }
      ''
        magick "${wallpaper}" -blur 0x20 "$out"
      '';
in
{
  # The repository owns GTK settings; replace existing unmanaged files.
  xdg.configFile."gtk-3.0/settings.ini".force = true;
  xdg.configFile."gtk-4.0/settings.ini".force = true;
  gtk = {
    enable = true;
    gtk2.force = true;
    theme = {
      name = "Dracula";
      package = pkgs.dracula-theme;
    };
    iconTheme.name = "Tela-dracula-dark";
    cursorTheme.name = "Dracula-cursors";
  };

  # Portable extension and theme assets as user data. Symlinks point into
  # the pinned store paths; Kubuntu's plasmashell/KWin resolve them through
  # the standard XDG user data location, so no Nix runtime is involved.
  xdg.dataFile = {
    "icons/Tela-dracula".source = "${pkgs.tela-icon-theme}/share/icons/Tela-dracula";
    "icons/Tela-dracula-dark".source = "${pkgs.tela-icon-theme}/share/icons/Tela-dracula-dark";
    "icons/Dracula-cursors".source = "${pkgs.dracula-theme}/share/icons/Dracula-cursors";
    "color-schemes/Dracula.colors".source = "${pkgs.dracula-theme}/share/color-schemes/Dracula.colors";
    "konsole/Dracula.colorscheme".source = pkgs.fetchurl {
      url = "https://raw.githubusercontent.com/dracula/konsole/d525667c48b37f76aa28df8968e988ba219d4448/Dracula.colorscheme";
      hash = "sha256-zZM6THm3gq/C6RxB9tQ0IxO1DxFfQbei6vEZboicXos=";
    };
  };

  xdg.dataFile."konsole/Dracula.profile".text = ''
    [General]
    Name=Dracula
    Parent=FALLBACK/

    [Appearance]
    ColorScheme=Dracula
    Font=FiraCode Nerd Font Mono,12,-1,5,50,0,0,0,0,0
  '';

  programs.plasma = {
    configFile."konsolerc"."Desktop Entry".DefaultProfile = lib.mkForce "Dracula.profile";
    configFile."kdeglobals".General.TerminalApplication = "alacritty";
    configFile."kdeglobals".General.TerminalService = "Alacritty.desktop";
    workspace = {
      wallpaper = wallpaper;
      # Apply the distro global theme first, then override its palette with Dracula.
      lookAndFeel = "org.kde.breezedark.desktop";
      widgetStyle = "breeze";
      colorScheme = "Dracula";
      theme = "breeze-dark";
      cursor.theme = "Dracula-cursors";
    };

    # Use the blurred derivation for KScreenLocker
    kscreenlocker.appearance.wallpaper = "${blurredWallpaper}";

    # plasma-manager's workspace.iconTheme option would generate a startup
    # script invoking pkgs.kdePackages.plasma-workspace's plasma-changeicons
    # through a /nix/store path. The KConfig key is written directly and the
    # distro helper from Kubuntu's plasma-workspace runs instead.
    configFile."kdeglobals".Icons.Theme = "Tela-dracula-dark";
    startup.startupScript.apply-icons = {
      text = ''
        /usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons Tela-dracula-dark
      '';
      priority = 2;
    };
  };
}
