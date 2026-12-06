{
  config,
  lib,
  pkgs,
  ...
}:
{
  # plasma-manager's generated desktop scripts call the historical `qdbus`
  # command name. Kubuntu ships the Qt6 tool as /usr/bin/qdbus6 (package
  # qdbus-qt6); /usr/lib/qt6/bin/qdbus is not on the session PATH and
  # /usr/bin/qdbus exists only when the deprecated Qt5-era qtchooser is
  # installed. Provide the expected command as a user-local wrapper.
  # Home Manager exports XDG_BIN_HOME for this directory but does not add
  # it to the session PATH (xdg.localBinInPath defaults to false), so the
  # wrapper is invisible outside the autostart runner below, which prepends
  # it explicitly. Should ~/.local/bin ever join the session PATH anyway,
  # the wrapper only resolves `qdbus` to the distro Qt6 tool — the one
  # command of that name on stock Kubuntu — and never a Nix binary.
  home.file.".local/bin/qdbus" = {
    text = ''
      #!/bin/sh
      exec /usr/bin/qdbus6 "$@"
    '';
    executable = true;
  };

  # Session environment for the Nix-managed native extension. Plasma's own
  # startup sources ~/.config/plasma-workspace/env/*.sh (verified in
  # Plasma 6.6's startplasma.cpp runEnvironmentScripts). The script only
  # appends the profile's QML directory, which contains exactly the one
  # extension module (org.kde.plasma.panelcolorizer) — a unique import name
  # that no distro module uses, so nothing distro-owned is shadowed. No Qt
  # plugin path, portal or session variables may ever be added here;
  # check-home-config enforces the content.
  xdg.configFile."plasma-workspace/env/nix-native-extensions.sh" = {
    text = ''
      # Managed by Home Manager: QML import path for the Nix-managed Plasma
      # extension (Panel Colorizer). Sourced by startplasma.
      nix_qml_import_path="${config.home.profileDirectory}/lib/qt-6/qml"
      export QML_IMPORT_PATH="''${QML_IMPORT_PATH:+$QML_IMPORT_PATH:}$nix_qml_import_path"
      export QML2_IMPORT_PATH="''${QML2_IMPORT_PATH:+$QML2_IMPORT_PATH:}$nix_qml_import_path"
    '';
    executable = true;
  };

  # The pinned plasma-manager generates /bin/sh scripts with Bash-only ERR
  # traps (script/write_config-adjacent startup children use `trap ... ERR`),
  # which Ubuntu's Dash does not support: a failed application would be
  # stamped successful and never retried. Run each child explicitly with
  # pinned Bash, and prepend the shim directory plus /usr/bin so the distro
  # qdbus6/plasma-apply-* commands resolve inside the generated scripts.
  xdg.dataFile."plasma-manager/run_all.sh".text = lib.mkForce ''
    #!${pkgs.bash}/bin/bash
    export PATH="${config.home.homeDirectory}/.local/bin:/usr/bin:$PATH"
    restart_file="${config.xdg.dataHome}/plasma-manager/services_to_restart"
    rm -f "$restart_file" || exit 1
    status=0
    for script in "${config.xdg.dataHome}/plasma-manager/${config.programs.plasma.startup.scriptsDir}"/*.sh; do
      if [[ -x "$script" ]]; then
        if ! ${pkgs.bash}/bin/bash "$script"; then
          printf 'Plasma startup script failed: %s\\n' "$script" >&2
          status=1
        fi
      fi
    done
    if [[ -f "$restart_file" ]]; then
      while IFS= read -r service; do
        if ! /usr/bin/systemctl --user restart "$service"; then
          printf 'Plasma service restart failed: %s\\n' "$service" >&2
          status=1
        fi
      done < <(sort -u "$restart_file")
    fi
    exit "$status"
  '';
}
