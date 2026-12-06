{ pkgs, ... }:
let
  # Official upstream binary, pinned to the release asset's SHA-256.
  qupathFiles = pkgs.stdenvNoCC.mkDerivation {
    pname = "qupath-files";
    version = "0.7.0";
    src = pkgs.fetchurl {
      url = "https://github.com/qupath/qupath/releases/download/v0.7.0/QuPath-v0.7.0-Linux.tar.xz";
      sha256 = "165e27a0731d58ba039e9d0d34a54acf896bb92e81922370df295cb85418ce53";
    };
    dontBuild = true;
    installPhase = ''
      runHook preInstall
      mkdir -p "$out"
      cp -r . "$out/"
      runHook postInstall
    '';
  };
  qupath = pkgs.buildFHSEnv {
    name = "qupath";
    targetPkgs =
      p: with p; [
        alsa-lib
        glib
        gtk3
        libGL
        libx11
        libxext
        libxi
        libxrender
        libxtst
        stdenv.cc.cc.lib
        zlib
      ];
    runScript = "${qupathFiles}/bin/QuPath";
  };
in
{
  home.packages = [
    pkgs.fiji
    qupath
  ];
  xdg.desktopEntries.qupath = {
    name = "QuPath";
    exec = "${qupath}/bin/qupath";
    categories = [
      "Science"
      "Education"
    ];
    terminal = false;
  };
}
