"""Discover an existing regular Firefox profile and link managed CSS safely."""
import argparse
import configparser
from pathlib import Path
import sys

NAMES = ("userChrome.css", "userContent.css")


def discover(root, override=None):
    ini = configparser.ConfigParser(interpolation=None)
    if not ini.read(root / "profiles.ini", encoding="utf-8"):
        return None
    profiles = []
    defaults = []
    for section in ini.sections():
        if not section.startswith("Profile"):
            continue
        item = ini[section]
        if item.get("IsRelative", "1") != "1":
            continue
        path = item.get("Path", "")
        if not path or Path(path).name != path or path in (".", ".."):
            continue
        candidate = root / path
        if candidate.is_symlink() or not candidate.is_dir():
            continue
        profiles.append(path)
        if item.get("Default") == "1":
            defaults.append(path)
    if override:
        return root / override if override in profiles else None
    install_defaults = {
        ini[s].get("Default", "")
        for s in ini.sections() if s.startswith("Install")
    }
    installs = configparser.ConfigParser(interpolation=None)
    installs.read(root / "installs.ini", encoding="utf-8")
    install_defaults.update(installs[s].get("Default", "") for s in installs.sections())
    install_defaults.discard("")
    if install_defaults:
        if len(install_defaults) != 1:
            return None
        selected = next(iter(install_defaults))
        return root / selected if selected in profiles else None
    choices = defaults or profiles
    return root / choices[0] if len(set(choices)) == 1 else None


def apply(root, source, override=None, remove=False):
    if root.is_symlink() or not root.is_dir():
        return False
    profile = discover(root, override)
    if profile is None:
        return False
    chrome = profile / "chrome"
    if chrome.is_symlink() or (chrome.exists() and not chrome.is_dir()):
        return False
    targets = [(chrome / name, source / name) for name in NAMES]
    def owned(dest, src):
        return dest.is_symlink() and dest.readlink() == src
    if remove:
        for dest, src in targets:
            if owned(dest, src):
                dest.unlink()
        return True
    if any(not src.is_file() for _, src in targets):
        return False
    if any((dest.exists() or dest.is_symlink()) and not owned(dest, src)
           for dest, src in targets):
        return False
    chrome.mkdir(exist_ok=True)
    created = []
    try:
        for dest, src in targets:
            if not owned(dest, src):
                dest.symlink_to(src)
                created.append(dest)
    except OSError:
        for dest in created:
            if owned(dest, source / dest.name):
                dest.unlink()
        raise
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--profile")
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    try:
        ok = apply(args.root, args.source, args.profile, args.remove)
    except (OSError, configparser.Error, UnicodeError) as exc:
        print(f"Cascade skipped: {exc}", file=sys.stderr)
        return
    print("Cascade CSS links updated." if ok else
          "Cascade skipped: no unambiguous existing profile or unmanaged CSS conflict.")


if __name__ == "__main__":
    main()
