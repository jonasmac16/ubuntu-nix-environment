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

    mkdir -p "$global/contents/previews"
    cp -a ${source}/Resources/LookAndFeel/Catppuccin-Mocha-Global/contents/previews/. \
      "$global/contents/previews/"
    install -m 0644 ${source}/Resources/splash-previews/Mocha.png \
      "$global/contents/previews/splash.png"

    install -D -m 0644 ${source}/generated/splash-qml/CatppuccinMocha-Splash.qml \
      "$global/contents/splash/Splash.qml"
    install -D -m 0644 ${source}/generated/splash/Catppuccin-Mocha-Peach-splash/contents/splash/images/busywidget.svg \
      "$global/contents/splash/images/busywidget.svg"
    install -m 0644 ${source}/Resources/splash-screen/contents/splash/images/Logo.png \
      "$global/contents/splash/images/Logo.png"

    mkdir -p "$aurorae"
    cp -a ${source}/Resources/Aurorae/CatppuccinMocha-Classic/. "$aurorae/"
    install -m 0644 ${source}/Resources/Aurorae/Common/Catppuccin-Classicrc \
      "$aurorae/CatppuccinMocha-Classicrc"

    install -D -m 0644 ${source}/LICENSE \
      "$out/share/doc/catppuccin-kde/LICENSE"
  '';
in
{
  config = lib.mkIf (flavor == "mocha") {
    xdg.dataFile."plasma/look-and-feel/${globalTheme}".source =
      "${kdeTheme}/${globalThemePath}";
    xdg.dataFile."aurorae/themes/${auroraeTheme}".source =
      "${kdeTheme}/${auroraePath}";
  };
}
