"""Synthetic fstab planning tests. No writes to /etc or mount operations."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "storage"))
from fstab import MARKER, candidate, parse, render, unit_name
from manifest import HOSTS, ManifestError, load, validate

HOME = "/home/test user"
BASE = "# existing configuration\nUUID=aaaa / ext4 defaults 0 1\n# preserve this comment\n"


class FstabTests(unittest.TestCase):
    def setUp(self):
        m = load(ROOT / "storage/fixtures/locations.json")
        ids = load(ROOT / "storage/fixtures/identities.json")
        effective = validate(m, ids)[HOSTS[0]]
        self.desired = {name: render(HOME, name, backend, 1234, 2345)
                        for name, backend in effective.items() if backend and backend["kind"] != "sync"}

    def plan(self, text=BASE, desired=None, active=(), aliases=None):
        return candidate(text, HOME, self.desired if desired is None else desired,
                         active, (aliases or {}).get)

    def test_render_and_unit_names(self):
        nas, archive, portable = (self.desired[n] for n in ("NAS", "Archive", "ExternalSSD"))
        self.assertIn("hard", nas.options.split(","))
        self.assertNotIn("soft", nas.options.split(","))
        self.assertIn("x-systemd.automount", nas.options.split(","))
        self.assertNotIn("x-systemd.automount", archive.options.split(","))
        self.assertNotIn("uid=", archive.options)
        self.assertIn("uid=1234", portable.options)
        self.assertIn("gid=2345", portable.options)
        self.assertEqual(portable.source, "UUID=ABCD-1234")
        self.assertIn(r"/home/test\040user/Storage/NAS", nas.line())
        self.assertEqual(unit_name(HOME + "/Storage/Field-work", "mount"),
                         r"home-test\x20user-Storage-Field\x2dwork.mount")
        self.assertEqual(unit_name(HOME + "/Storage/Field-work", "automount"),
                         r"home-test\x20user-Storage-Field\x2dwork.automount")

    def test_preservation_and_idempotence(self):
        planned = self.plan()
        self.assertTrue(planned.startswith(BASE))
        self.assertEqual(planned, self.plan(planned, active=[e.target for e in self.desired.values()]))
        _, records = parse(planned)
        self.assertEqual({r.owner for r in records if r.owner}, set(self.desired))
        self.assertEqual(self.plan(planned, desired={}), BASE)

    def test_foreign_target_source_and_alias(self):
        archive = self.desired["Archive"]
        for line, aliases in ((archive.line(), {}),
                              (replace(archive, target="/mnt/old").line(), {}),
                              (replace(archive, source="LABEL=old", target="/mnt/old").line(),
                               {"LABEL=old": archive.source[5:]}),
                              (replace(archive, source="/dev/sdz1", target="/mnt/old").line(), {})):
            with self.subTest(line=line), self.assertRaises(ManifestError):
                self.plan(BASE + line, aliases=aliases)

    def test_active_changes_refused(self):
        planned = self.plan()
        archive = self.desired["Archive"]
        with self.assertRaises(ManifestError):
            self.plan(planned, desired={}, active=[archive.target])
        with self.assertRaises(ManifestError):
            self.plan(active=[archive.target])
        changed = dict(self.desired, Archive=replace(archive, options=archive.options + ",ro"))
        with self.assertRaises(ManifestError):
            self.plan(planned, desired=changed, active=[archive.target])

    def test_malformed_ownership_refused(self):
        for line in (MARKER + "Archive\n", MARKER + "Archive\n" + self.desired["NAS"].line()):
            with self.subTest(line=line), self.assertRaises(ManifestError):
                self.plan(BASE + line)


if __name__ == "__main__":
    unittest.main()
