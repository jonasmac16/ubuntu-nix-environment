"""Synthetic enrollment fixtures; no real devices or Vault writes."""

import copy
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'storage'))
from enroll import plan_enrollment, plan_unenroll, publish_manifest, select
from manifest import HOSTS, ManifestError, load
from status import Mount
from transaction import snapshot

HOME = '/home/jonas'
UUID = '11111111-1111-4111-8111-111111111111'
PART = {'name': '/dev/sdz1', 'maj:min': '65:1', 'type': 'part', 'uuid': UUID,
        'fstype': 'ext4', 'label': 'fixture', 'mountpoints': [None], 'ro': False}
TREE = {'blockdevices': [{'name': '/dev/sdz', 'maj:min': '65:0', 'type': 'disk',
                         'children': [PART]}]}


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load(ROOT / 'storage/locations.json')

    def select(self, tree=TREE, mounts=(), fstab=''):
        return select(tree, mounts, fstab, '/dev/sdz1', HOME, 'Archive')

    def test_select_and_conflicts(self):
        self.assertEqual(self.select(), (PART, 'none'))
        self.assertEqual(self.select(fstab=f'UUID={UUID} {HOME}/Storage/Archive ext4 defaults 0 2\n')[1],
                         'adoption required')
        self.assertEqual(self.select(fstab='LABEL=fixture /mnt/old ext4 defaults 0 2\n')[1],
                         'migration required')
        for text in (f'UUID={UUID} / ext4 defaults 0 1\n',
                     f'UUID={UUID} /mnt/a ext4 defaults 0 2\nUUID={UUID} /mnt/b ext4 defaults 0 2\n',
                     f'UUID=other {HOME}/Storage/Archive ext4 defaults 0 2\n'):
            with self.subTest(text=text), self.assertRaises(ManifestError):
                self.select(fstab=text)

    def test_system_disk_and_duplicate_uuid(self):
        for sibling in (dict(PART, name='/dev/sdz2', **{'maj:min': '65:2'}, uuid='other', mountpoints=['/']),
                        dict(PART, name='/dev/sdz2', **{'maj:min': '65:2'})):
            tree = copy.deepcopy(TREE)
            tree['blockdevices'][0]['children'].append(sibling)
            with self.assertRaises(ManifestError):
                self.select(tree=tree)

    def test_unmanaged_active_and_bind_refused(self):
        for root in ('/', '/subdir'):
            with self.assertRaises(ManifestError):
                self.select(mounts=[Mount('1', '65:1', root, '/mnt/old', 'ext4', ('rw',))])

    def test_defaults_and_redacted_preview(self):
        for kind, scope, policy in (('internal', [HOSTS[0]], 'always'),
                                    ('portable', 'all-personal', 'on-demand')):
            updated, preview = plan_enrollment(self.manifest, 'Archive', PART, HOSTS[0], HOME, kind, public=True)
            self.assertEqual(preview['hosts'], scope)
            self.assertEqual(preview['mountPolicy'], policy)
            self.assertNotIn(UUID, str(preview))
            self.assertEqual(updated['locations']['Archive']['backends'][0]['uuid'], UUID)
        updated, preview = plan_enrollment(self.manifest, 'ExternalSSD', PART, HOSTS[0], HOME,
                                           'portable', 'always', [HOSTS[1]], public=False)
        self.assertEqual(preview['mountPolicy'], 'always')
        self.assertNotIn(UUID, str(updated))
        self.assertEqual(updated['locations']['ExternalSSD']['backends'][0]['identityRef'], 'drive-ExternalSSD')

    def test_invalid_scope_and_replacement(self):
        with self.assertRaises(ManifestError):
            plan_enrollment(self.manifest, 'Archive', PART, HOSTS[0], HOME, 'internal', hosts=[HOSTS[1]], public=True)
        updated, _ = plan_enrollment(self.manifest, 'Archive', PART, HOSTS[0], HOME, 'internal', public=True)
        same, _ = plan_enrollment(updated, 'Archive', PART, HOSTS[0], HOME, 'internal', public=True)
        self.assertEqual(updated, same)
        with self.assertRaises(ManifestError):
            plan_enrollment(updated, 'Archive', dict(PART, uuid='22222222-2222-4222-8222-222222222222'),
                            HOSTS[0], HOME, 'internal', public=True)
        removed, affected = plan_unenroll(updated, 'Archive')
        self.assertEqual(removed, self.manifest)
        self.assertEqual(affected, [[HOSTS[0]]])

    def test_atomic_write_and_stale_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'locations.json'
            path.write_bytes((ROOT / 'storage/locations.json').read_bytes())
            before = snapshot(path, os.getuid())
            updated, _ = plan_enrollment(self.manifest, 'Archive', PART, HOSTS[0], HOME, 'internal', public=True)
            def fail():
                raise ManifestError('stale device')
            with self.assertRaises(ManifestError):
                publish_manifest(path, before, updated, fail)
            self.assertEqual(snapshot(path, os.getuid()), before)
            self.assertTrue(publish_manifest(path, before, updated, lambda: None))
            self.assertEqual(load(path), updated)
            with self.assertRaises(ManifestError):
                publish_manifest(path, before, self.manifest, lambda: None)
            self.assertFalse(publish_manifest(path, snapshot(path, os.getuid()), updated, fail))


if __name__ == '__main__':
    unittest.main()
