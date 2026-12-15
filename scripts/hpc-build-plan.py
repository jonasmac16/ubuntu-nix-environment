"""Reject unexpected local derivations in the Nix 2.20 dry-run format.

Names are a conservative operational check, not a security boundary.
"""
import re
import sys

allowed = re.compile(
    r"(?:starship-config|micro-settings|eza-theme|yazi-settings|yazi-theme|"
    r"atuin-theme-catppuccin|atuin-config|home-manager-files|home-manager-path|"
    r"home-manager-generation|hm-modules-messages|cleanup|check-link-targets\.sh|"
    r"hm-session-vars\.sh|dummy-xdg-mime-dirs[12]|builder\.pl|link|"
    r"activation-script|hm-putter\.json|hm_[A-Za-z0-9._-]+|yazi-[0-9.]+)"
)


def validate(text):
    lines = text.splitlines()
    for i, line in enumerate(lines):
        match = re.fullmatch(r"these (\d+) derivations? will be built:", line.strip())
        if not match:
            continue
        count = int(match[1])
        for row in lines[i + 1:i + 1 + count]:
            item = re.fullmatch(r"\s*/nix/store/[a-z0-9]{32}-(.+)\.drv", row)
            if not item or not allowed.fullmatch(item[1]):
                raise ValueError("Unexpected local build: " + row)
        if len(lines[i + 1:i + 1 + count]) != count:
            raise ValueError("Truncated build plan")
        return
    if any(".drv" in line for line in lines):
        raise ValueError("Unrecognized build plan")


if __name__ == "__main__":
    validate(sys.stdin.read())
