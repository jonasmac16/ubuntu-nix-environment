"""Exercise Bash completion with deterministic tmux responses."""
from pathlib import Path
import subprocess

script = Path(__file__).with_name("completions") / "tmux-hpc.bash"
test = r'''
source "$1"
_bmrc_tmux_query() {
  case $1 in
    list-commands)
      printf '%s\n' 'attach-session (attach) [-dErx] [-t target-session]' 'new-session (new) [-Ad] [-s session-name]' 'select-window (selectw) [-t target-window]' ;;
    list-sessions) printf '%s\n' research nextflow ;;
    list-windows) printf '%s\n' research:0 research:1 ;;
  esac
}
COMP_WORDS=(tmux-hpc att); COMP_CWORD=1
_bmrc_tmux_complete
[[ " ${COMPREPLY[*]} " == *" attach-session "* ]] || exit 1
COMP_WORDS=(tmux-hpc reload); COMP_CWORD=1
_bmrc_tmux_complete
[[ ${COMPREPLY[*]} == reload-config ]] || exit 6
COMP_WORDS=(tmux-hpc attach -); COMP_CWORD=2
_bmrc_tmux_complete
[[ " ${COMPREPLY[*]} " == *" -t "* ]] || exit 2
COMP_WORDS=(tmux-hpc attach -t re); COMP_CWORD=3
_bmrc_tmux_complete
[[ ${COMPREPLY[*]} == research ]] || exit 3
COMP_WORDS=(tmux-hpc select-window -t ''); COMP_CWORD=3
_bmrc_tmux_complete
[[ ${#COMPREPLY[@]} == 2 ]] || exit 4
COMP_WORDS=(apply-hpc --en); COMP_CWORD=1
_bmrc_apply_complete
[[ ${COMPREPLY[*]} == --enable-auto-enter ]] || exit 5
'''
subprocess.run(["bash", "-c", test, "bash", str(script)], check=True)
