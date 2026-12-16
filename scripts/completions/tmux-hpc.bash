# Bash completion for the native dedicated HPC tmux socket.
# Source this file; no runtime initialization or Nix database access.
_bmrc_tmux_query() {
  /usr/bin/tmux -L bmrc-hpc "$@" 2>/dev/null
}

_bmrc_tmux_complete() {
  local cur prev command='' canonical='' line name alias usage flags='' item i
  local alias_re='^[[:space:]]*\(([^)]*)\)'
  local -a commands=(reload-config) options=()
  COMPREPLY=()
  cur=${COMP_WORDS[COMP_CWORD]}
  prev=${COMP_WORDS[COMP_CWORD-1]}
  for ((i=1; i<COMP_CWORD; i++)); do
    case ${COMP_WORDS[i]} in
      -c) ((i+=1)) ;;
      -*) ;;
      *) command=${COMP_WORDS[i]}; break ;;
    esac
  done
  # list-commands is available even when no tmux server is running.
  while IFS= read -r line; do
    [[ -n $line ]] || continue
    name=${line%% *}
    commands+=("$name")
    alias=''
    usage=${line#"$name"}
    if [[ $usage =~ $alias_re ]]; then
      alias=${BASH_REMATCH[1]}
      commands+=("$alias")
      usage=${usage#*\)}
    fi
    if [[ $command == "$name" || ( -n $alias && $command == "$alias" ) ]]; then
      canonical=$name
      # tmux usage groups short switches in brackets, e.g. [-dEP].
      while [[ $usage =~ \[-([a-zA-Z0-9]+) ]]; do
        flags=${BASH_REMATCH[1]}
        for ((i=0; i<${#flags}; i++)); do
          options+=("-${flags:i:1}")
        done
        usage=${usage#*"${BASH_REMATCH[0]}"}
      done
    fi
  done < <(_bmrc_tmux_query list-commands)
  if [[ -z $command ]]; then
    if [[ $cur == -* ]]; then
      mapfile -t COMPREPLY < <(compgen -W '-2 -C -D -N -T -u -v -V -c' -- "$cur")
    else
      mapfile -t COMPREPLY < <(compgen -W "${commands[*]}" -- "$cur")
    fi
    return 0
  fi
  case $prev in
    -t|-s)
      case $canonical:$prev in
        new-session:-s|rename-session:-s) return 0 ;;
        *session*:*|switch-client:*|has-session:*)
          while IFS= read -r item; do
            [[ $item == "$cur"* ]] && COMPREPLY+=("$item")
          done < <(_bmrc_tmux_query list-sessions -F '#{session_name}')
          ;;
        *window*:*)
          while IFS= read -r item; do
            [[ $item == "$cur"* ]] && COMPREPLY+=("$item")
          done < <(_bmrc_tmux_query list-windows -a -F '#{session_name}:#{window_index}')
          ;;
        *pane*:*)
          while IFS= read -r item; do
            [[ $item == "$cur"* ]] && COMPREPLY+=("$item")
          done < <(_bmrc_tmux_query list-panes -a -F '#{session_name}:#{window_index}.#{pane_index}')
          ;;
      esac
      # Readline treats colon as a word break by default.
      if [[ $cur == *:* && $COMP_WORDBREAKS == *:* ]]; then
        local prefix=${cur%:*}:
        for i in "${!COMPREPLY[@]}"; do COMPREPLY[i]=${COMPREPLY[i]#"$prefix"}; done
      fi
      ;;
    -c) mapfile -t COMPREPLY < <(compgen -d -- "$cur") ;;
    *)
      if [[ $cur == -* ]]; then
        mapfile -t COMPREPLY < <(compgen -W "${options[*]}" -- "$cur" | sort -u)
      fi
      ;;
  esac
  return 0
}

_bmrc_apply_complete() {
  COMPREPLY=()
  [[ $COMP_CWORD == 1 ]] || return 0
  mapfile -t COMPREPLY < <(compgen -W '--enable-auto-enter --disable-auto-enter' -- "${COMP_WORDS[COMP_CWORD]}")
}
complete -F _bmrc_tmux_complete tmux-hpc
complete -F _bmrc_apply_complete apply-hpc
