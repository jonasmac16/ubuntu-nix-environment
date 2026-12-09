{
  config,
  lib,
  pkgs,
  desktopAutoBackAndForthSource,
  ...
}:
let
  desktopCount = builtins.length config.programs.plasma.kwin.virtualDesktops.names;
  script = pkgs.runCommand "desktop-auto-back-and-forth" { } ''
    cp -r ${desktopAutoBackAndForthSource}/package "$out"
    chmod -R u+w "$out"
    cp ${desktopAutoBackAndForthSource}/LICENSE "$out/LICENSE"
    substituteInPlace "$out/contents/code/main.js" \
      --replace-fail '"Meta+" + i' '"Meta+" + (i === 10 ? 0 : i)'
    # Extend the upstream history state, rather than registering a second tracker.
    substituteInPlace "$out/contents/code/main.js" \
      --replace-fail '        for (var i = 1; i < 11; i++) {' '        registerShortcut("Toggle Last Used Desktop", "Toggle Last Used Desktop", "Meta+Z", () => {
                const target = workspace.desktops.find(d => d.id === this.previousDesktop);
                if (target && target.id !== workspace.currentDesktop.id) {
                    workspace.currentDesktop = target;
                }
            });
            for (var i = 1; i < 11; i++) {'
    # Modified upstream GPL-2.0-or-later source; retain its copyright notice.
    sed -i '1i // Modified 2026-12-09: Meta+0 and last-used desktop toggle.' "$out/contents/code/main.js"
  '';
in
{
  xdg.dataFile."kwin/scripts/desktop-auto-back-and-forth".source = script;
  programs.plasma.configFile.kwinrc.Plugins."desktop-auto-back-and-forthEnabled" = true;
  programs.plasma.shortcuts.kwin =
    lib.listToAttrs (
      map (n: {
        name = "Switch to Desktop ${toString n} (AutoBackAndForth)";
        value = if n > desktopCount then [ ] else "Meta+${if n == 10 then "0" else toString n}";
      }) (lib.range 1 10)
    )
    // {
      "Toggle Last Used Desktop" = "Meta+Z";
    };
}
