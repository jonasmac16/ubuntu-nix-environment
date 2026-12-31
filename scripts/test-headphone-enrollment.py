"""Offline enrollment and profile regression tests."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
from unittest.mock import patch

repo = Path(__file__).resolve().parents[1]
helper = runpy.run_path(str(repo / "scripts/enroll-headphones"))
validate = helper["validate_profile"]
enroll = helper["enroll"]
registry = helper["validate_registry"]
node = "bluez_output.02_00_00_00_00_01.1"
profile = b"Preamp: -4.0 dB\nFilter 1: ON PK Fc 100 Hz Gain 3.0 dB Q 1.000\n"
meta = {
    "measurement": "Synthetic test only",
    "source_url": "https://example.invalid/test",
    "source_revision": "test",
    "target": "test",
    "generation": "test",
    "mode": "test",
    "attribution_license": "test",
}


def rejects(fn):
    try:
        fn()
    except (ValueError, OSError):
        return
    raise AssertionError("invalid input accepted")


assert validate(profile) == hashlib.sha256(profile).hexdigest()
for bad in (
    b"frequency,raw\n20,8.73\n",
    profile.replace(b"-4.0", b"4.0"),
    profile.replace(b"-4.0", b"0.0"),
    profile.replace(b"PK", b"LP"),
    profile.replace(b"100 Hz", b"30000 Hz"),
    profile.replace(b"1.000", b"0"),
    profile.replace(b"3.0", b"nan"),
    profile.replace(b"Filter 1", b"Filter 2"),
    profile.replace(b"ON", b"OFF"),
    profile + b"invalid\n",
    profile.replace(b"\n", b"\x0b"),
):
    rejects(lambda: validate(bad))
rejects(lambda: helper["validate_metadata"]("Soundcore Q45", meta))
rejects(lambda: helper["address_for"]("../../escape"))
rejects(lambda: helper["no_duplicates"]([("a", 1), ("a", 2)]))

graph = [{
    "type": "PipeWire:Interface:Node",
    "info": {"props": {"node.name": node, "media.class": "Audio/Sink",
                       "api.bluez5.profile": "a2dp-sink",
                       "api.bluez5.address": "02:00:00:00:00:01"}},
}, {
    "type": "PipeWire:Interface:Node",
    "info": {"props": {"node.name": node + "hfp", "media.class": "Audio/Sink",
                       "api.bluez5.profile": "headset-head-unit"}},
}]
with patch("subprocess.run", return_value=subprocess.CompletedProcess(
    ["/usr/bin/pw-dump"], 0, stdout=json.dumps(graph)
)) as run:
    assert [item["node"] for item in helper["discover"]()] == [node]
    assert run.call_args.args[0] == ["/usr/bin/pw-dump"]
    assert run.call_count == 1

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    (root / "profiles").mkdir()
    (root / "devices.json").write_text("{}\n")
    source = root / "local.txt"
    source.write_bytes(profile)

    def add(**kwargs):
        return enroll(root, node, "Test headphone", source, meta, **kwargs)

    assert not add(dry_run=True)
    assert not add(confirm=lambda _: "no")
    assert registry(root) == {}
    assert list((root / "profiles").iterdir()) == []
    assert add(confirm=lambda _: "YES")
    assert not add(confirm=lambda _: "YES")
    assert len(registry(root)) == 1
    assert len(list((root / "profiles").iterdir())) == 1
    source.write_bytes(profile.replace(b"3.0", b"2.0"))
    rejects(lambda: add(confirm=lambda _: "YES"))
    assert not add(replace=True, confirm=lambda _: "no")
    assert add(replace=True, confirm=lambda _: "YES")
    assert len(registry(root)) == 1
    assert enroll(root, "bluez_output.02_00_00_00_00_02.1", "Second", source,
                  meta, confirm=lambda _: "YES")
    assert len(registry(root)) == 2
    assert len(list((root / "profiles").iterdir())) == 2
    # A tampered profile must fail validation.
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    target = root / "profiles" / (digest + ".txt")
    target.write_bytes(profile)
    rejects(lambda: registry(root))
    target.unlink()
    target.symlink_to(source)
    rejects(lambda: registry(root))

registry(repo / "home/desktop/headphones")
print("Headphone enrollment regression checks passed.")
