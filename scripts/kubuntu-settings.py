#!/usr/bin/env python3
"""Read the repository's deliberately small, strict YAML settings subset.

Only the documented mapping and double-quoted string scalars are accepted.
No YAML tags, aliases, implicit types, duplicate keys or extra documents.
This keeps bootstrap independent of Nix, pip and privileged package installs.
"""
import argparse
import json
from pathlib import Path
import re
import sys

DEFAULT = Path(__file__).resolve().parent.parent / "kubuntu-settings.yml"
KEYS = ("version", "release_name", "ubuntu_codename", "architecture")


def load_settings(path=DEFAULT):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    values = {}
    root = False
    for number, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not root:
            if line != "kubuntu:":
                raise ValueError(f"line {number}: expected kubuntu: mapping")
            root = True
            continue
        match = re.fullmatch(r'  ([a-z_]+): ("[^"\\]*")', line)
        if not match:
            raise ValueError(f"line {number}: expected a double-quoted string setting")
        key, scalar = match.groups()
        if key not in KEYS or key in values:
            raise ValueError(f"line {number}: unknown or duplicate key {key}")
        values[key] = json.loads(scalar)
    if not root or set(values) != set(KEYS):
        raise ValueError("missing required Kubuntu settings")
    if not re.fullmatch(r"[0-9]{2}\.(04|10)", values["version"]):
        raise ValueError("version must be YY.04 or YY.10")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 -]{0,79}", values["release_name"]) or values["release_name"].endswith(" "):
        raise ValueError("invalid release_name")
    if not re.fullmatch(r"[a-z][a-z0-9]{0,31}", values["ubuntu_codename"]):
        raise ValueError("invalid ubuntu_codename")
    if values["architecture"] != "amd64":
        raise ValueError("only amd64 is supported")
    return {"kubuntu": values}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", type=Path, default=DEFAULT)
    parser.add_argument("--format", choices=("json", "shell"), default="json")
    args = parser.parse_args()
    try:
        settings = load_settings(args.settings)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Kubuntu settings: {exc}", file=sys.stderr)
        return 1
    encoded = json.dumps(settings, separators=(",", ":"), sort_keys=True)
    if args.format == "shell":
        print("\t".join([*(settings["kubuntu"][key] for key in KEYS), encoded]))
    else:
        print(encoded)
    return 0


if __name__ == "__main__":
    sys.exit(main())
