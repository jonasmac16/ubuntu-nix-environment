{
  config,
  lib,
  pkgs,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  wallpaper = pkgs.fetchurl {
    url = "https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg";
    hash = "sha256-WBckmZfFnLGWpKTk3ln9NDVWEB+EQ6/ufWtCS7RU21M=";
  };

  blurredWallpaper =
    pkgs.runCommand "blurred-lockscreen-wallpaper.png" { nativeBuildInputs = [ pkgs.imagemagick ]; }
      ''
        magick "${wallpaper}" -blur 0x20 "$out"
      '';

  gtkTheme = pkgs.catppuccin-gtk.override {
    variant = flavor;
    accents = [ "peach" ];
    size = "standard";
    tweaks = [ "rimless" ];
  };

  cursorName = "catppuccin-${flavor}-peach-cursors";
  cursorTheme = pkgs.catppuccin-cursors."${flavor}Peach";
  papirus = pkgs.catppuccin-papirus-folders.override {
    inherit flavor;
    accent = "peach";
  };
  gtkFlavor =
    lib.toUpper (builtins.substring 0 1 flavor)
    + builtins.substring 1 (builtins.stringLength flavor) flavor;
in
{
  xdg.configFile."gtk-3.0/settings.ini".force = true;
  xdg.configFile."gtk-4.0/settings.ini".force = true;
  gtk = {
    enable = true;
    gtk2.force = true;
    theme = {
      name = "Catppuccin-${gtkFlavor}-Standard-Peach-Dark";
      package = gtkTheme;
    };
    iconTheme = {
      name = if flavor == "latte" then "Papirus-Light" else "Papirus-Dark";
      package = papirus;
    };
    cursorTheme = {
      name = cursorName;
      package = cursorTheme;
    };
  };

  xdg.dataFile."color-schemes/Catppuccin${gtkFlavor}Peach.colors".source =
    ./themes/Catppuccin${gtkFlavor}Peach.colors;

  programs.plasma = {
    workspace = {
      wallpaper = wallpaper;
      lookAndFeel =
        if flavor == "mocha" then
          "Catppuccin-Mocha-Peach"
        else
          "org.kde.breezedark.desktop";
      widgetStyle = "breeze";
      colorScheme = "Catppuccin${gtkFlavor}Peach";
      theme = if flavor == "latte" then "breeze" else "breeze-dark";
      cursor.theme = cursorName;
    };

    kscreenlocker.appearance.wallpaper = "${blurredWallpaper}";

    configFile."kdeglobals".Icons.Theme = if flavor == "latte" then "Papirus-Light" else "Papirus-Dark";
    startup.startupScript.apply-icons = {
      text = ''
        /usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons ${
          if flavor == "latte" then "Papirus-Light" else "Papirus-Dark"
        }
      '';
      priority = 2;
    };
  };
}
