#!/usr/bin/env python3
"""Patch the pinned FirefoxPWA 2.20.1 toolbar startup behaviour."""

from pathlib import Path
import sys


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: patch-firefoxpwa-toolbar.py browser.sys.mjs")

    path = Path(sys.argv[1])
    lines = path.read_text().splitlines(keepends=True)

    gate_matches = [
        index
        for index, line in enumerate(lines)
        if line.strip().startswith(
            "if (!xPref.get(ChromeLoader.PREF_ENABLE_HIDING_ICON_BAR))"
        )
    ]
    if len(gate_matches) != 1:
        raise SystemExit(
            "Expected one FirefoxPWA toolbar preference gate, "
            f"found {len(gate_matches)}; review the pinned upstream source."
        )

    gate_index = gate_matches[0]
    indent = lines[gate_index][: len(lines[gate_index]) - len(lines[gate_index].lstrip())]
    lines[gate_index] = (
        indent
        + "// Managed by Home Manager: always hide standalone PWA toolbar.\\n"
    )

    visibility_matches = [
        index
        for index, line in enumerate(lines)
        if line.lstrip().startswith("let shownByDefault =")
    ]
    if len(visibility_matches) != 1:
        raise SystemExit(
            "Expected one FirefoxPWA toolbar visibility setting, "
            f"found {len(visibility_matches)}; review the pinned upstream source."
        )

    visibility_index = visibility_matches[0]
    if visibility_index < 2:
        raise SystemExit("FirefoxPWA toolbar startup block is shorter than expected.")

    indent = lines[visibility_index][: len(lines[visibility_index]) - len(lines[visibility_index].lstrip())]
    lines[visibility_index - 2 : visibility_index + 1] = [
        indent
        + "Services.xulStore.setValue(window.document.documentURI, iconBar.id, 'collapsed', 'true');\\n",
        indent + "let shownByDefault = false;\\n",
    ]

    path.write_text("".join(lines))


if __name__ == "__main__":
    main()
