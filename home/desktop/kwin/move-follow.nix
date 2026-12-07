{ pkgs, ... }:
let
  moveAndFollow = pkgs.runCommand "kwin-move-and-follow" { } ''
        mkdir -p "$out/contents/code"
        cat > "$out/metadata.json" <<'EOF'
    {
      "KPlugin": {
        "Name": "Move Window and Follow Desktop",
        "Description": "Move the active window to a virtual desktop and switch to it",
        "Icon": "preferences-desktop-virtual",
        "Id": "move-and-follow",
        "Version": "1.0",
        "License": "MIT"
      },
      "X-Plasma-API": "javascript",
      "X-Plasma-MainScript": "code/main.js",
      "KPackageStructure": "KWin/Script"
    }
    EOF
        cat > "$out/contents/code/main.js" <<'EOF'
    /*
     * Register one native KWin shortcut for each configured virtual desktop.
     * KWin's scripting API changes the active window's desktop list directly,
     * then switches the workspace to that same VirtualDesktop object.
     */
    const desktopLimit = Math.min(workspace.desktops.length, 10);

    for (let index = 0; index < desktopLimit; index++) {
        const number = index + 1;
        const key = number === 10 ? "Meta+Shift+0" : "Meta+Shift+" + number;
        const title = "Move window to desktop " + number + " and follow";

        registerShortcut(title, title, key, function () {
            const targetDesktop = workspace.desktops[index];
            if (!targetDesktop) {
                return;
            }
            const window = workspace.activeWindow;
            if (!window || window.desktopWindow || window.dock || window.splash || window.tooltip || window.popupMenu) {
                return;
            }

            window.desktops = [targetDesktop];
            workspace.currentDesktop = targetDesktop;
        });
    }
    EOF
  '';
in
{
  # Deploy a native KWin script. This replaces the older third-party script
  # and the plasma-manager command-launcher workaround.
  xdg.dataFile."kwin/scripts/move-and-follow".source = moveAndFollow;
  programs.plasma.configFile."kwinrc".Plugins = {
    "move-and-followEnabled" = true;
    "move-windows-to-desktopsEnabled" = false;
  };
}
