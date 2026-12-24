"""Inactive migration executor preflight, no actual mounts or writes."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from fstab import render
from manifest import ManifestError
from provision import reviewed_migration
from status import Mount

HOME = '/home/jonas'
BACKEND = {'kind': 'nfs', 'source': 'nas.example.invalid:/data', 'nfsVersion': '4.2',
           'mountPolicy': 'on-demand', 'options': {}}


class Systemd:
    def show(self, unit):
        return {'LoadState': 'not-found'}


class MigrationApplyTests(unittest.TestCase):
    def test_inactive_migration_preview(self):
        entry = render(HOME, 'NAS', BACKEND, 1000, 1000)
        old = entry.line().replace(entry.target, '/mnt/old')
        result = reviewed_migration(HOME, 'NAS', {'NAS': entry}, old, Systemd(),
                                    [], {'blockdevices': []})
        self.assertEqual(result.operation, 'migrate')
        self.assertIn(entry.line(), result.text)
        self.assertNotIn('/mnt/old', result.text)

    def test_active_adoption_refused(self):
        entry = render(HOME, 'NAS', BACKEND, 1000, 1000)
        mount = Mount('42', '0:31', '/', entry.target, 'nfs4', ('rw',), BACKEND['source'])
        with self.assertRaises(ManifestError):
            reviewed_migration(HOME, 'NAS', {'NAS': entry}, entry.line(), Systemd(),
                               [mount], {'blockdevices': []})

    def test_foreign_old_unit_refused(self):
        class Foreign:
            def show(self, unit):
                return {'LoadState': 'loaded', 'SourcePath': '/etc/other'}
        entry = render(HOME, 'NAS', BACKEND, 1000, 1000)
        with self.assertRaises(ManifestError):
            reviewed_migration(HOME, 'NAS', {'NAS': entry},
                               entry.line().replace(entry.target, '/mnt/old'), Foreign(),
                               [], {'blockdevices': []})


if __name__ == '__main__':
    unittest.main()
