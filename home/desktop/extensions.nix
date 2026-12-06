{
  pkgs,
  nokaraSource,
  windowTitleSource,
  ...
}:
let
  # Data-only extension assets. The Kubuntu-owned Plasma, KWin, Qt and KDE
  # frameworks applications are never installed from Nix; each data-only
  # extension below ships portable user data into XDG directories, where
  # the distro shell discovers it:
  #
  #  - Window Title (harunkrl fork, pinned flake input) is pure QML and is
  #    copied without any build step.
  #  - PlasMusic Toolbar's nixpkgs package is a stdenvNoCC data copy of the
  #    pinned upstream v4.3.1 source; only its plasmoid files are linked
  #    here. plasma-manager's automatic home.packages install of the package
  #    is neutralized in the flake overlay.
  #  - Kröhnkite's nixpkgs package builds the pinned Codeberg 0.9.9.2 source
  #    with tsc/kpackagetool6 at build time only; the installed script below
  #    is declarative QML/JavaScript with no native library.
  #  - Nokara (n3thshan fork of the retired Kara applet, pinned flake input)
  #    is pure QML/JavaScript with no native library; only its metadata.json
  #    and contents/ are copied and linked as user data.
  #  - The Dracula KDE color scheme comes from the pinned dracula/gtk source
  #    data in nixpkgs (pure theme files, no binaries).
  #
  # Panel Colorizer is the single deliberate Nix-managed native exception
  # (no Kubuntu package exists upstream, and the repository owner chose the
  # Nix route over dropping the widget): plasma-manager's panel module
  # installs its package into home.packages automatically, so its applet
  # lands in the profile's share directory and distro plasmashell discovers
  # it through the generic Linux XDG_DATA_DIRS integration. The
  # plasma-workspace/env script below adds the profile's QML import path so
  # the compiled module resolves. The trade-off is documented in
  # docs/kubuntu-migration.md: the plugin is compiled against the pinned
  # Nix Qt/KF6/Plasma and must be live-verified on the distro Plasma 6.6
  # host.
  windowTitle = pkgs.stdenvNoCC.mkDerivation {
    pname = "plasma-window-title";
    version = "0.9.0-unstable-${windowTitleSource.shortRev}";
    src = windowTitleSource;
    dontBuild = true;
    installPhase = ''
      mkdir -p $out/share/plasma/plasmoids/org.kde.windowtitle
      cp -r metadata.json contents $out/share/plasma/plasmoids/org.kde.windowtitle/
    '';
  };
  # Nokara is a pure-data Plasma applet: the pinned upstream revision ships
  # only metadata.json and contents/ (QML, JavaScript and the kcfg schema),
  # no compiled plugin. The derivation therefore copies data only — no build
  # step and no upstream install script — and the applet is linked into the
  # standard user XDG data directory below, exactly like Window Title and
  # PlasMusic Toolbar.
  nokara = pkgs.stdenvNoCC.mkDerivation {
    pname = "plasma-nokara";
    version = "v1-unstable-${nokaraSource.shortRev}";
    src = nokaraSource;
    dontBuild = true;
    installPhase = ''
      mkdir -p $out/share/plasma/plasmoids/com.n3thshan.nokara
      cp -r metadata.json contents $out/share/plasma/plasmoids/com.n3thshan.nokara/
    '';
  };
in
{
  xdg.dataFile = {
    "plasma/plasmoids/org.kde.windowtitle".source =
      "${windowTitle}/share/plasma/plasmoids/org.kde.windowtitle";
    "plasma/plasmoids/plasmusic-toolbar".source =
      "${pkgs.plasmusic-toolbar-data}/share/plasma/plasmoids/plasmusic-toolbar";
    "plasma/plasmoids/com.n3thshan.nokara".source =
      "${nokara}/share/plasma/plasmoids/com.n3thshan.nokara";
    "kwin/scripts/krohnkite".source = "${pkgs.kdePackages.krohnkite}/share/kwin/scripts/krohnkite";
  };
}
