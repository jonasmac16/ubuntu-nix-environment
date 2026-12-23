"""Pure storage manifest tests: no real disks, mounts, credentials or sudo."""

import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "storage"))
from manifest import CANONICAL, HOSTS, ManifestError, exclusions, fstab_escape, load, validate


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.public = load(ROOT / "storage/locations.json")
        self.fixture = load(ROOT / "storage/fixtures/locations.json")
        self.identities = load(ROOT / "storage/fixtures/identities.json")

    def test_disabled_defaults(self):
        effective = validate(self.public, {})
        self.assertEqual(set(effective), set(HOSTS))
        for locations in effective.values():
            self.assertEqual(set(locations), set(CANONICAL))
            self.assertTrue(all(v is None for v in locations.values()))
        self.assertEqual(set(exclusions(self.public)), {f"Storage/{n}" for n in CANONICAL})

    def test_fixture_scope_and_policies(self):
        public = validate(self.fixture)
        self.assertNotIn("source", public[HOSTS[0]]["ExternalSSD"])
        resolved = validate(self.fixture, self.identities)
        for host in HOSTS:
            self.assertEqual(resolved[host]["ExternalSSD"]["source"], "ABCD-1234")
            self.assertEqual(resolved[host]["ExternalSSD"]["mountPolicy"], "on-demand")
            self.assertEqual(resolved[host]["NAS"]["mountPolicy"], "on-demand")
        self.assertEqual(resolved[HOSTS[0]]["Archive"]["mountPolicy"], "always")
        self.assertEqual(resolved[HOSTS[0]]["Archive"]["passNo"], 2)
        self.assertEqual(resolved[HOSTS[1]]["Archive"]["mountPolicy"], "always")
        self.assertIsNone(resolved[HOSTS[2]]["Archive"])
        self.assertEqual(resolved[HOSTS[2]]["OneDrive"]["client"], "onedrive")

    def test_unsafe_names_and_backup(self):
        for name in ("..", "A/B", "a\\b", "nas", "Storage", "bad\nname", "-x"):
            with self.subTest(name=name), self.assertRaises(ManifestError):
                m = copy.deepcopy(self.public)
                m["locations"][name] = {"backupExclude": True, "backends": []}
                validate(m)
        self.public["locations"]["Backup"]["backupExclude"] = False
        with self.assertRaises(ManifestError):
            validate(self.public)

    def test_bad_backend_fields(self):
        backend = self.fixture["locations"]["ExternalSSD"]["backends"][0]
        for changes in ({"hosts": ["bmrc-hpc"]}, {"hosts": []}, {"hosts": [HOSTS[0], HOSTS[0]]},
                        {"mountPolicy": "sometimes"}, {"filesystem": "swap"},
                        {"uuid": "ABCD-1234"}, {"options": {"bind": True}},
                        {"options": {"readOnly": "false"}}, {"options": {"fileMask": "0778"}},
                        {"passNo": 2}, {"dump": True}, {"migrationApproved": True}):
            with self.subTest(changes=changes), self.assertRaises(ManifestError):
                m = copy.deepcopy(self.fixture)
                m["locations"]["ExternalSSD"]["backends"][0] = dict(backend, **changes)
                validate(m)

    def test_duplicate_identity_and_host_conflicts(self):
        backend = self.fixture["locations"]["ExternalSSD"]["backends"][0]
        for other in (dict(backend), dict(backend, identityRef="alias", hosts=[HOSTS[0]])):
            with self.subTest(other=other), self.assertRaises(ManifestError):
                m = copy.deepcopy(self.fixture)
                m["locations"]["Fieldwork"] = {"backupExclude": True, "backends": [other]}
                validate(m, dict(self.identities, alias="abcd-1234"))
        self.fixture["locations"]["ExternalSSD"]["backends"].append(dict(backend, identityRef="other"))
        with self.assertRaises(ManifestError):
            validate(self.fixture)

    def test_missing_invalid_and_redacted_identity(self):
        for bad in ({}, dict(self.identities, **{"fixture-portable": "PRIVATE invalid value"}),
                    dict(self.identities, **{"fixture-nas": "nas.example.invalid:/../unsafe"})):
            with self.subTest(bad=bad), self.assertRaises(ManifestError) as caught:
                validate(self.fixture, bad)
            self.assertNotIn("PRIVATE", str(caught.exception))
            self.assertNotIn("/../unsafe", str(caught.exception))

    def test_fstab_escape_and_duplicate_json(self):
        self.assertEqual(fstab_escape("/home/test user/Storage/NAS"), r"/home/test\040user/Storage/NAS")
        self.assertEqual(fstab_escape("a\\b#c"), r"a\134b\043c")
        with self.assertRaises(ManifestError):
            fstab_escape("a\nb")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "duplicate.json"
            path.write_text('{"version":1,"version":2}')
            with self.assertRaises(ManifestError):
                load(path)


if __name__ == "__main__":
    unittest.main()
