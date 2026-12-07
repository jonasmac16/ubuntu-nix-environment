#!/usr/bin/env bash
set -euo pipefail

# Ansible permits an unpublished effect; absence is not a login failure.
if ! status=$(/usr/bin/dpkg-query -W -f='${Status}' kwin-effect-roundcorners 2>/dev/null); then
  echo "Rounded Corners package unavailable; skipping optional effect." >&2
  exit 0
fi
if [[ $status != 'install ok installed' ]]; then
  echo "Rounded Corners package not installed; skipping optional effect." >&2
  exit 0
fi

# Wait for the distro KWin D-Bus interface, not merely the session bus.
for ((attempt = 0; attempt < 15; attempt++)); do
  if /usr/bin/qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
if ((attempt == 15)); then
  echo "Rounded Corners: KWin D-Bus interface unavailable." >&2
  exit 1
fi

/usr/bin/kwriteconfig6 --file kwinrc --group Plugins --key kwin4_effect_shapecornersEnabled true
/usr/bin/qdbus6 org.kde.KWin /KWin reconfigure
loaded=$(/usr/bin/qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects)
if ! grep -Fxq kwin4_effect_shapecorners <<<"$loaded"; then
  /usr/bin/qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect kwin4_effect_shapecorners
fi
loaded=$(/usr/bin/qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects)
if ! grep -Fxq kwin4_effect_shapecorners <<<"$loaded"; then
  echo "Rounded Corners failed to load; check the native kwin-effect-roundcorners package and KWin journal." >&2
  exit 1
fi
