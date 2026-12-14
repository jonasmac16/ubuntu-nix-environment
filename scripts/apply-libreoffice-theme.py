#!/usr/bin/env python3
"""Safely apply staged Catppuccin LibreOffice palette and application colours."""

from __future__ import annotations

import argparse
import datetime as dt
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import xml.etree.ElementTree as ET

OOR_NS = "http://openoffice.org/2001/registry"
COLOR_SCHEME_PATH = "/org.openoffice.Office.UI/ColorScheme/ColorSchemes"


def backup_file(path: Path) -> Path:
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    backup = path.with_name(f"{path.name}.{stamp}.bak")
    shutil.copy2(path, backup)
    return backup


def atomic_write(path: Path, payload: bytes, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp_name, mode)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def locate_profile(config_home: Path, explicit: Path | None) -> Path:
    if explicit is not None:
        user_dir = explicit.expanduser().resolve()
        if not (user_dir / "registrymodifications.xcu").is_file():
            raise ValueError(
                "registrymodifications.xcu not found. Open LibreOffice once, "
                "enable application theming, close it, and retry."
            )
        return user_dir

    base = config_home / "libreoffice"
    candidates = sorted(
        p for p in base.glob("*/user")
        if (p / "registrymodifications.xcu").is_file()
    )
    if not candidates:
        raise ValueError(
            f"No LibreOffice profile found below {base}. Open LibreOffice once, "
            "enable application theming, close it, and retry."
        )
    if len(candidates) > 1:
        formatted = "\n  ".join(str(p) for p in candidates)
        raise ValueError(
            "Multiple LibreOffice profiles found; select one with --profile-dir:\n  "
            + formatted
        )
    return candidates[0]


def load_theme_assets(assets_dir: Path):
    soc_files = sorted(assets_dir.glob("catppuccin-*-peach.soc"))
    if len(soc_files) != 1:
        raise ValueError(
            f"Expected exactly one staged Catppuccin *-peach.soc file in "
            f"{assets_dir}; found {len(soc_files)}."
        )
    soc_path = soc_files[0]
    xcu_path = soc_path.with_suffix(".xcu")
    if not xcu_path.is_file():
        raise ValueError(f"Matching application-colour fragment is missing: {xcu_path}")

    soc_bytes = soc_path.read_bytes()
    try:
        soc_root = ET.fromstring(soc_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid Catppuccin palette XML: {exc}") from exc
    if not soc_root.tag.endswith("color-table"):
        raise ValueError("The staged .soc file is not a LibreOffice colour table.")

    xcu_bytes = xcu_path.read_bytes()
    try:
        wrapper = b'<oor:items xmlns:oor="' + OOR_NS.encode() + b'">'
        fragment_root = ET.fromstring(wrapper + xcu_bytes + b"</oor:items>")
    except ET.ParseError as exc:
        raise ValueError(f"Invalid Catppuccin application-colour fragment: {exc}") from exc
    if len(fragment_root) != 1 or fragment_root[0].tag != "item":
        raise ValueError("The staged .xcu file must contain exactly one item.")
    item = fragment_root[0]
    if item.get(f"{{{OOR_NS}}}path") != COLOR_SCHEME_PATH:
        raise ValueError("The staged .xcu fragment has an unexpected configuration path.")
    nodes = item.findall("node")
    if len(nodes) != 1:
        raise ValueError("The staged .xcu fragment must define exactly one colour scheme.")
    theme_name = nodes[0].get(f"{{{OOR_NS}}}name", "")
    if not theme_name.startswith("Catppuccin ") or not theme_name.endswith(" - peach"):
        raise ValueError(f"Unexpected Catppuccin colour-scheme name: {theme_name!r}")
    return soc_path, soc_bytes, xcu_bytes, theme_name


def registry_with_theme(registry_bytes: bytes, fragment: bytes, theme_name: str) -> bytes:
    try:
        root = ET.fromstring(registry_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"LibreOffice registry XML is invalid: {exc}") from exc
    if root.tag != f"{{{OOR_NS}}}items":
        raise ValueError("LibreOffice registry root is not an oor:items element.")

    for item in root.findall("item"):
        if item.get(f"{{{OOR_NS}}}path") != COLOR_SCHEME_PATH:
            continue
        if any(
            node.get(f"{{{OOR_NS}}}name") == theme_name
            for node in item.findall("node")
        ):
            return registry_bytes

    prefix_match = re.search(rb"<([A-Za-z_][A-Za-z0-9_.-]*):items\b", registry_bytes)
    if prefix_match is None:
        raise ValueError("Could not identify the LibreOffice registry root prefix.")
    closing_tag = b"</" + prefix_match.group(1) + b":items>"
    close_at = registry_bytes.rfind(closing_tag)
    if close_at < 0 or registry_bytes[close_at + len(closing_tag):].strip():
        raise ValueError("Could not safely identify the end of the LibreOffice registry.")

    updated = (
        registry_bytes[:close_at]
        + b"\n"
        + fragment.strip()
        + b"\n"
        + registry_bytes[close_at:]
    )
    try:
        ET.fromstring(updated)
    except ET.ParseError as exc:
        raise ValueError(f"Merged LibreOffice registry XML is invalid: {exc}") from exc
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Safely add the currently staged Catppuccin LibreOffice theme."
    )
    parser.add_argument(
        "--profile-dir",
        type=Path,
        help="LibreOffice user profile directory containing registrymodifications.xcu.",
    )
    parser.add_argument(
        "--assets-dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Directory containing the staged .soc and .xcu theme assets.",
    )
    args = parser.parse_args()

    config_home = Path(
        os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
    ).expanduser()
    user_dir = locate_profile(config_home, args.profile_dir)
    registry = user_dir / "registrymodifications.xcu"
    soc_path, soc_bytes, xcu_bytes, theme_name = load_theme_assets(
        args.assets_dir.expanduser().resolve()
    )
    original_registry = registry.read_bytes()
    updated_registry = registry_with_theme(original_registry, xcu_bytes, theme_name)

    palette_dir = user_dir / "config"
    palette_dest = palette_dir / soc_path.name
    if palette_dest.exists() and palette_dest.read_bytes() != soc_bytes:
        print(f"Backed up existing palette to {backup_file(palette_dest)}")
    if not palette_dest.exists() or palette_dest.read_bytes() != soc_bytes:
        palette_dir.mkdir(parents=True, exist_ok=True)
        mode = stat.S_IMODE(palette_dest.stat().st_mode) if palette_dest.exists() else 0o644
        atomic_write(palette_dest, soc_bytes, mode)
        print(f"Installed palette: {palette_dest}")
    else:
        print(f"Palette already current: {palette_dest}")

    if updated_registry != original_registry:
        print(f"Backed up LibreOffice preferences to {backup_file(registry)}")
        atomic_write(registry, updated_registry, stat.S_IMODE(registry.stat().st_mode))
        print(f"Registered application colour scheme: {theme_name}")
    else:
        print(f"Application colour scheme already registered: {theme_name}")

    print(
        f"Restart LibreOffice and select '{theme_name}' in "
        "Tools > Options > LibreOffice > Appearance."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: {exc}") from exc
