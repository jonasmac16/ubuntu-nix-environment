#!/usr/bin/env bash
# Shared desktop guard. No eval or privileged dependency installation.
load_kubuntu_settings() {
  local settings
  if ! command -v python3 >/dev/null 2>&1; then
    printf '%s\n' 'Python 3 is required to validate Kubuntu settings before deployment.' >&2
    return 1
  fi
  settings=$(python3 "$repo/scripts/kubuntu-settings.py" --settings "${KUBUNTU_SETTINGS_FILE:-$repo/kubuntu-settings.yml}" --format shell) || return 1
  # shellcheck disable=SC2034 # JSON is consumed by scripts/apply.
  IFS= -r kubuntu_version kubuntu_release_name kubuntu_codename kubuntu_architecture kubuntu_settings_json <<<"$settings"
}

require_kubuntu_target() {
  local ID='' VERSION_ID='' VERSION_CODENAME='' UBUNTU_CODENAME=''
  load_kubuntu_settings || return 1
  # shellcheck disable=SC1091
  source /etc/os-release || return 1
  if [[ $ID != ubuntu || $VERSION_ID != "$kubuntu_version" ||
    ${VERSION_CODENAME:-${UBUNTU_CODENAME:-}} != "$kubuntu_codename" ||
    ${UBUNTU_CODENAME:-$kubuntu_codename} != "$kubuntu_codename" ||
    $(dpkg --print-architecture) != "$kubuntu_architecture" ]]; then
    printf 'Require Kubuntu %s (%s, %s, %s); found %s %s (%s / %s).\n' \
      "$kubuntu_version" "$kubuntu_release_name" "$kubuntu_codename" "$kubuntu_architecture" \
      "$ID" "$VERSION_ID" "$VERSION_CODENAME" "$UBUNTU_CODENAME" >&2
    return 1
  fi
  case "$(hostname -s)" in
    workstation-orcrb | laptop-xps | laptop-xps-2in1)
      ;;
    *)
      printf '%s\n' 'Unsupported local desktop hostname.' >&2
      return 1
      ;;
  esac
}
\t' read -r kubuntu_version kubuntu_release_name kubuntu_codename kubuntu_architecture kubuntu_settings_json <<<"$settings"
}

require_kubuntu_target() {
  local ID= VERSION_ID= VERSION_CODENAME= UBUNTU_CODENAME=
  load_kubuntu_settings || return 1
  # shellcheck disable=SC1091
  source /etc/os-release || return 1
  if [[ $ID != ubuntu || $VERSION_ID != "$kubuntu_version" ||
    ${VERSION_CODENAME:-${UBUNTU_CODENAME:-}} != "$kubuntu_codename" ||
    ${UBUNTU_CODENAME:-$kubuntu_codename} != "$kubuntu_codename" ||
    $(dpkg --print-architecture) != "$kubuntu_architecture" ]]; then
    printf 'Require Kubuntu %s (%s, %s, %s); found %s %s (%s / %s).\n' \
      "$kubuntu_version" "$kubuntu_release_name" "$kubuntu_codename" "$kubuntu_architecture" \
      "$ID" "$VERSION_ID" "$VERSION_CODENAME" "$UBUNTU_CODENAME" >&2
    return 1
  fi
  case "$(hostname -s)" in
    workstation-orcrb | laptop-xps | laptop-xps-2in1) ;;
    *)
      printf '%s\n' 'Unsupported local desktop hostname.' >&2
      return 1
      ;;
  esac
}
