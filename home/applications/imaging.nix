{
  config,
  lib,
  pkgs,
  ...
}:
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
  # QuPath bundles JavaFX, whose ES2/OpenGL pipeline extracts libprism_es2.so
  # at runtime and fails to load it inside the default FHS environment:
  # libXxf86vm.so.1 is missing, so Prism silently falls back to its software
  # pipeline (verified on laptop-xps with -Dprism.verbose=true; the pinned
  # upstream binary, launcher and desktop entry are unchanged). Fix it inside
  # the FHS boundary, never with an outer wrapper: add the missing library and
  # the pinned Nix Mesa drivers to the namespace, and let the FHS profile
  # (sourced by the generated init script before QuPath runs) point Mesa at
  # those store paths for DRI/GBM/EGL discovery. Store paths are reachable
  # because buildFHSEnv binds /nix and the packages below.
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
        libxxf86vm
        mesa
      ];
    profile = ''
      export LIBGL_DRIVERS_PATH="${lib.getLib pkgs.mesa}/lib/dri"
      export GBM_BACKENDS_PATH="${lib.getLib pkgs.mesa}/lib/gbm"
      export __EGL_VENDOR_LIBRARY_FILENAMES="${lib.getLib pkgs.mesa}/share/glvnd/egl_vendor.d/50_mesa.json"
    '';
    runScript = "${qupathFiles}/bin/QuPath";
  };
  # Fiji's bundled JogAmp (3D Viewer) extracts libnativewindow_x11.so at
  # runtime, which needs libXxf86vm.so.1; the pinned package does not ship or
  # expose it (verified on laptop-xps: the unwrapped and nixGL-only viewer
  # both failed on exactly that library). Prepend the pinned libxxf86vm to the
  # launcher's runtime library path - a Nix store dependency, no host paths or
  # hardcoded hashes - and compose with the Home Manager Mesa wrapper, which
  # the launcher execs first; the dependency prefix therefore lands after the
  # nixGL setup, matching the successful combined trial. Preserve the JDK 11
  # launcher, desktop entry and updater policy exactly.
  fiji = config.lib.nixGL.wrap (
    pkgs.fiji.overrideAttrs (old: {
      postInstall = (old.postInstall or "") + ''
        wrapProgram "$out/bin/fiji" --prefix LD_LIBRARY_PATH : "${lib.getLib pkgs.libxxf86vm}/lib"
      '';
    })
  );
in
{
  home.packages = [
    fiji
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
