{
  pkgs,
  nokaraSource,
  windowTitleSource,
  ...
}:
let
  mkDataApplet =
    {
      pname,
      version,
      src,
      id,
      postPatch ? "",
    }:
    pkgs.stdenvNoCC.mkDerivation {
      inherit
        pname
        version
        src
        postPatch
        ;
      dontBuild = true;
      installPhase = ''
        mkdir -p "$out/share/plasma/plasmoids/${id}"
        cp -r metadata.json contents "$out/share/plasma/plasmoids/${id}/"
      '';
    };
  windowTitle = mkDataApplet {
    pname = "plasma-window-title";
    version = "0.9.0-unstable-${windowTitleSource.shortRev}";
    src = windowTitleSource;
    id = "org.kde.windowtitle";
  };
  nokara = mkDataApplet {
    pname = "plasma-nokara";
    version = "v1-unstable-${nokaraSource.shortRev}";
    src = nokaraSource;
    id = "com.n3thshan.nokara";
    postPatch = ''
      substituteInPlace contents/ui/DesktopRepresentation.qml \
        --replace-fail 'color: Kirigami.Theme.highlightColor' \
          'color: isActive && !isAddButton ? "#fab387" : Kirigami.Theme.highlightColor'
      substituteInPlace contents/ui/DesktopRepresentation.qml \
        --replace-fail 'color: Kirigami.Theme.textColor' \
          'color: isActive && !isAddButton ? "#1e1e2e" : Kirigami.Theme.textColor'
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
