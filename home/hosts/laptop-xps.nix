{ ... }:

{
  imports = [
    ../laptop-power.nix
    ../applications/development.nix
    ../applications/imaging.nix
    ../applications/workflows.nix
  ];

  desktop.workspaces.profile = "research";

  # Keep the iGPU laptop profile separate for future hardware-specific settings.

  # Apply 125% fractional scaling to the internal eDP panel only. Resolve
  # the live KScreen output at login so external displays keep their own scale.
  programs.plasma.startup.startupScript.internal-display-scale = {
    priority = 8;
    runAlways = true;
    text = ''
      for attempt in {1..30}; do
        output_id="$(/usr/bin/kscreen-doctor -o 2>/dev/null | /usr/bin/awk '/^Output: / && /eDP-/ { print $2; exit }')"
        if [[ -n "$output_id" ]]; then
          current_scale="$(/usr/bin/kscreen-doctor -o | /usr/bin/awk -v id="$output_id" '
            $1 == "Output:" { in_output = ($2 == id); next }
            in_output && $1 == "Scale:" { print $2; exit }
          ')"
          if [[ "$current_scale" != "1.25" ]]; then
            if ! /usr/bin/kscreen-doctor "output.$output_id.scale.1.25"; then
              sleep 1
              continue
            fi
          fi
          exit 0
        fi
        sleep 1
      done
      echo "laptop-xps: internal eDP display not found; skipped 125% scaling." >&2
      exit 1
    '';
  };
}
