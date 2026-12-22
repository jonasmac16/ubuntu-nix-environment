{
  pkgs,
  ...
}:
let
  upstreamRevision = "0bab93dfe231b79fb53ad913020de76e00473112";
  source = ./kde-auto-paste;
  pythonRuntime = pkgs.python3.withPackages (pythonPackages: [
    pythonPackages.dbus-python
    pythonPackages.pygobject3
  ]);
  helper =
    pkgs.runCommand "kde-auto-paste-${upstreamRevision}"
      {
        nativeBuildInputs = [ pythonRuntime ];
      }
      ''
        # Exercise the exact isolated interpreter used by the user service.
        export PYTHONDONTWRITEBYTECODE=1
        export PYTHONPYCACHEPREFIX="$TMPDIR/pycache"
        python -c 'import dbus; from gi.events import GLibEventLoop; from gi.repository import GLib, GLibUnix'
        python -m unittest discover -s ${source}/tests -v
        python -m py_compile ${source}/auto_paste.py ${source}/support/*.py

        install -d "$out/lib/kde-auto-paste/support"
        install -d "$out/share/licenses/kde-auto-paste"
        install -m 755 ${source}/auto_paste.py "$out/lib/kde-auto-paste/auto_paste.py"
        cp -R ${source}/support/. "$out/lib/kde-auto-paste/support/"
        install -m 644 ${source}/LICENSE "$out/share/licenses/kde-auto-paste/LICENSE"
        install -m 644 ${source}/UPSTREAM.md "$out/share/licenses/kde-auto-paste/UPSTREAM.md"
      '';
in
{
  # The helper is deliberately scoped to the shared desktop module. bmrc-hpc
  # has its own Home Manager composition and does not import this module.
  systemd.user.services.auto-paste = {
    Unit = {
      Description = "Paste selections from KDE Klipper and Emojier";
      Documentation = [
        "https://github.com/vasi/kde-auto-paste/tree/${upstreamRevision}"
      ];
      PartOf = [ "graphical-session.target" ];
      After = [
        "plasma-kwin_wayland.service"
        "plasma-plasmashell.service"
      ];
      ConditionEnvironment = "WAYLAND_DISPLAY";
      StartLimitIntervalSec = 60;
      StartLimitBurst = 3;
    };
    Service = {
      ExecStart = "${pythonRuntime}/bin/python ${helper}/lib/kde-auto-paste/auto_paste.py";
      Environment = [ "PYTHONUNBUFFERED=1" ];
      Restart = "on-failure";
      RestartSec = 10;
    };
    Install.WantedBy = [ "plasma-workspace.target" ];
  };
}
