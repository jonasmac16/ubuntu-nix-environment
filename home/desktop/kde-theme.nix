{
  config,
  lib,
  pkgs,
  ...
}:
let
  flavor = config.desktop.theme.catppuccin.flavor;
  source = ./themes/kde-v0.4.0;
  globalTheme = "Catppuccin-Mocha-Peach";
  globalThemePath = "share/plasma/look-and-feel/${globalTheme}";
  auroraeTheme = "CatppuccinMocha-Classic";
  auroraePath = "share/aurorae/themes/${auroraeTheme}";

  # This assembles only the upstream-generated user-data assets. It does not
  # build or install Plasma, KWin, Qt, KF6 or any native runtime component.
  kdeTheme = pkgs.runCommand "catppuccin-kde-mocha-peach-v0.4.0" { } ''
    global="$out/${globalThemePath}"
    aurorae="$out/${auroraePath}"

    install -D -m 0644 \
      ${source}/generated/look-and-feel/Classic/Catppuccin-Mocha-Peach/metadata.desktop \
      "$global/metadata.desktop"
    install -D -m 0644 \
      ${source}/generated/look-and-feel/Classic/Catppuccin-Mocha-Peach/metadata.json \
      "$global/metadata.json"
    install -D -m 0644 \
      ${source}/generated/look-and-feel/Classic/Catppuccin-Mocha-Peach/contents/defaults \
      "$global/contents/defaults"

    # Install each preview as a regular file. Archive-mode copying preserves
    # upstream directory modes and can make the destination unwritable while
    # this derivation is still assembling the package.
    install -D -m 0644 \
      ${source}/Resources/LookAndFeel/Catppuccin-Mocha-Global/contents/previews/preview.png \
      "$global/contents/previews/preview.png"
    install -D -m 0644 \
      ${source}/Resources/LookAndFeel/Catppuccin-Mocha-Global/contents/previews/fullscreenpreview.jpg \
      "$global/contents/previews/fullscreenpreview.jpg"
    install -D -m 0644 ${source}/Resources/splash-previews/Mocha.png \
      "$global/contents/previews/splash.png"

    install -D -m 0644 ${source}/generated/splash-qml/CatppuccinMocha-Splash.qml \
      "$global/contents/splash/Splash.qml"
    install -D -m 0644 ${source}/generated/splash/Catppuccin-Mocha-Peach-splash/contents/splash/images/busywidget.svg \
      "$global/contents/splash/images/busywidget.svg"
    install -m 0644 ${source}/Resources/splash-screen/contents/splash/images/Logo.png \
      "$global/contents/splash/images/Logo.png"

    # Install Aurorae files individually with normal read-only data-file
    # modes; do not preserve source directory permissions from upstream.
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/metadata.desktop \
      "$aurorae/metadata.desktop"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/metadata.json \
      "$aurorae/metadata.json"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/alldesktops.svg \
      "$aurorae/alldesktops.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/close.svg \
      "$aurorae/close.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/decoration.svg \
      "$aurorae/decoration.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/keepabove.svg \
      "$aurorae/keepabove.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/keepbelow.svg \
      "$aurorae/keepbelow.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/maximize.svg \
      "$aurorae/maximize.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/minimize.svg \
      "$aurorae/minimize.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/CatppuccinMocha-Classic/restore.svg \
      "$aurorae/restore.svg"
    install -D -m 0644 ${source}/Resources/Aurorae/Common/Catppuccin-Classicrc \
      "$aurorae/CatppuccinMocha-Classicrc"

    install -D -m 0644 ${source}/LICENSE \
      "$out/share/doc/catppuccin-kde/LICENSE"
  '';
in
{
  config = lib.mkIf (flavor == "mocha") {
    xdg.dataFile."plasma/look-and-feel/${globalTheme}".source = "${kdeTheme}/${globalThemePath}";
    xdg.dataFile."aurorae/themes/${auroraeTheme}".source = "${kdeTheme}/${auroraePath}";
  };
}
