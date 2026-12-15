"""Parse the BMRC GPFS users fileset quota; fail closed on ambiguity."""
import sys


def free_bytes(text):
    rows = [line.split() for line in text.splitlines()]
    matches = [r for r in rows if r[:3] == ["WTGPFS3", "users", "USR"]]
    if len(matches) != 1:
        raise ValueError("Expected exactly one users fileset quota")
    used, soft, hard, doubtful = map(int, matches[0][3:7])
    limits = [n for n in (soft, hard) if n > 0]
    if not limits or min(used, doubtful) < 0:
        raise ValueError("Missing or invalid quota")
    return max(0, min(limits) - used - doubtful) * 1024


if __name__ == "__main__":
    print(free_bytes(sys.stdin.read()))
