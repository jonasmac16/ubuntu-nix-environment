#!/usr/bin/env python3
"""Regression checks for the user-scoped Yogurt hybrid-meeting audio sink."""

from pathlib import Path

repo = Path(__file__).resolve().parent.parent
desktop = (repo / "home/desktop/default.nix").read_text()
module = (repo / "home/desktop/yogurt-hybrid-audio.nix").read_text()
docs = (repo / "docs/application-modules.md").read_text()

assert "./yogurt-hybrid-audio.nix" in desktop
assert 'pipewire/pipewire-pulse.conf.d/yogurt-hybrid-silent-sink.conf' in module
assert "pulse.cmd = [" in module
assert 'cmd = "load-module"' in module
assert "module-null-sink" in module
assert "sink_name=yogurt_hybrid_silent" in module
assert "device.description=Yogurt_Hybrid_Silent_Output" in module
assert "set-default-sink" not in module
assert "set-default-source" not in module
assert "Yogurt Hybrid Meeting" in docs
assert "yogurt_hybrid_silent.monitor" in docs
assert "restore" in docs.lower()
assert "bmrc-hpc" in docs

print("Yogurt hybrid-meeting audio sink checks passed")
