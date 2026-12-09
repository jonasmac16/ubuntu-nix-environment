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

      # Upstream retains the legacy KF5 ServiceTypes field. Plasma 6 requires
      # KPackageStructure at the top level of metadata.json instead.
      ${pkgs.jq}/bin/jq '
        .KPackageStructure = "Plasma/Applet"
        | .KPlugin |= del(.ServiceTypes)
      ' metadata.json > metadata.json.tmp
      mv metadata.json.tmp metadata.json

      ${pkgs.jq}/bin/jq -e '
        .KPackageStructure == "Plasma/Applet"
        and .KPlugin.Id == "com.n3thshan.nokara"
        and (.KPlugin.ServiceTypes == null)
      ' metadata.json >/dev/null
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
