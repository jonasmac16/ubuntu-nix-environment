#!/usr/bin/env bash
set -euo pipefail
clean() {
  local value=${1:0:48}
  printf '%s' "${value//[^a-zA-Z0-9_.:@+-]/_}"
}
case ${1:-} in
  slurm)
    if [[ -n ${SLURM_JOB_ID:-} ]]; then
      printf 'job:%s' "$(clean "$SLURM_JOB_ID")"
      [[ -z ${SLURM_ARRAY_TASK_ID:-} ]] || printf ' array:%s' "$(clean "$SLURM_ARRAY_TASK_ID")"
      [[ -z ${SLURM_CPUS_PER_TASK:-} ]] || printf ' cpu/task:%s' "$(clean "$SLURM_CPUS_PER_TASK")"
    else
      printf 'unallocated'
    fi
    ;;
  modules)
    [[ -z ${LOADEDMODULES:-} ]] || printf 'modules:%s' "$(clean "$LOADEDMODULES")"
    ;;
  *) exit 2 ;;
esac
