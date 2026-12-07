{
  config,
  lib,
  pkgs,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  palette = (import ./catppuccin-palette.nix).${flavor};
  paletteRgb = color:
    let
      hex = lib.removePrefix "#" color;
      pair = index: builtins.fromJSON "0x${builtins.substring index 2 hex}";
    in
    lib.concatStringsSep "," (map (index: toString (pair index)) [ 0 2 4 ]);

  wallpaper = pkgs.fetchurl {
    url = "https://getwallpapers.com/wallpaper/full/4/3/9/347106.jpg";
    hash = "sha256-WBckmZfFnLGWpKTk3ln9NDVWEB+EQ6/ufWtCS7RU21M=";
  };

  blurredWallpaper =
    pkgs.runCommand "blurred-lockscreen-wallpaper.png"
      { nativeBuildInputs = [ pkgs.imagemagick ]; }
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
  cursorTheme = pkgs.catppuccin-cursors.${flavor}Peach;
  papirus = pkgs.catppuccin-papirus-folders.override {
    inherit flavor;
    accent = "peach";
  };
  gtkFlavor = lib.toUpper (builtins.substring 0 1 flavor) + builtins.substring 1 (builtins.stringLength flavor) flavor;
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

  xdg.dataFile."color-schemes/Catppuccin-${gtkFlavor}-Peach.colors".source =
    pkgs.writeText "Catppuccin-${gtkFlavor}-Peach.colors" ''
      [General]
      Name=Catppuccin ${gtkFlavor} Peach
      ColorScheme=Catppuccin-${gtkFlavor}-Peach
      [Colors:Window]
      BackgroundNormal=${paletteRgb palette.base}
      BackgroundAlternate=${paletteRgb palette.mantle}
      ForegroundNormal=${paletteRgb palette.text}
      ForegroundInactive=${paletteRgb palette.subtext1}
      ForegroundActive=${paletteRgb palette.peach}
      DecorationFocus=${paletteRgb palette.peach}
      DecorationHover=${paletteRgb palette.blue}
      [Colors:View]
      BackgroundNormal=${paletteRgb palette.base}
      BackgroundAlternate=${paletteRgb palette.mantle}
      ForegroundNormal=${paletteRgb palette.text}
      ForegroundInactive=${paletteRgb palette.subtext1}
      ForegroundActive=${paletteRgb palette.peach}
      DecorationFocus=${paletteRgb palette.peach}
      DecorationHover=${paletteRgb palette.blue}
      [Colors:Button]
      BackgroundNormal=${paletteRgb palette.surface0}
      BackgroundAlternate=${paletteRgb palette.surface1}
      ForegroundNormal=${paletteRgb palette.text}
      ForegroundInactive=${paletteRgb palette.subtext1}
      ForegroundActive=${paletteRgb palette.peach}
      DecorationFocus=${paletteRgb palette.peach}
      DecorationHover=${paletteRgb palette.blue}
      [Colors:Selection]
      BackgroundNormal=250,179,135
      BackgroundAlternate=250,179,135
      ForegroundNormal=30,30,46
      ForegroundInactive=30,30,46
      ForegroundActive=30,30,46
      DecorationFocus=250,179,135
      DecorationHover=250,179,135
      [Colors:Tooltip]
      BackgroundNormal=${paletteRgb palette.surface0}
      BackgroundAlternate=${paletteRgb palette.surface1}
      ForegroundNormal=${paletteRgb palette.text}
      ForegroundInactive=${paletteRgb palette.subtext1}
      ForegroundActive=${paletteRgb palette.peach}
      [Colors:Complementary]
      BackgroundNormal=${paletteRgb palette.base}
      BackgroundAlternate=${paletteRgb palette.mantle}
      ForegroundNormal=${paletteRgb palette.text}
      ForegroundInactive=${paletteRgb palette.subtext1}
      ForegroundActive=${paletteRgb palette.peach}
    '';

  programs.plasma = {
    workspace = {
      wallpaper = wallpaper;
      lookAndFeel = "org.kde.breezedark.desktop";
      widgetStyle = "breeze";
      colorScheme = "Catppuccin-${gtkFlavor}-Peach";
      theme = if flavor == "latte" then "breeze" else "breeze-dark";
      cursor.theme = cursorName;
    };

    kscreenlocker.appearance.wallpaper = "${blurredWallpaper}";

    configFile."kdeglobals".Icons.Theme = if flavor == "latte" then "Papirus-Light" else "Papirus-Dark";
    startup.startupScript.apply-icons = {
      text = ''
        /usr/lib/x86_64-linux-gnu/libexec/plasma-changeicons ${if flavor == "latte" then "Papirus-Light" else "Papirus-Dark"}
      '';
      priority = 2;
    };
  };
}
