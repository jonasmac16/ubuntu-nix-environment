"""Pure privileged preflight tests; no root operations or real mounts."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from fstab import render
from manifest import ManifestError
from provision import inspect_state, packages
from status import Mount

HOME = '/home/jonas'
BACKEND = {'kind': 'nfs', 'source': 'nas.example.invalid:/data', 'nfsVersion': '4.2',
           'mountPolicy': 'on-demand', 'options': {}}


class Systemd:
    def show(self, unit):
        return {'LoadState': 'not-found'}


class ProvisionTests(unittest.TestCase):
    def test_disabled_and_fresh_network(self):
        self.assertEqual(inspect_state(HOME, {'NAS': None}, {}, '# keep\n', Systemd(),
                                       [], {'blockdevices': []}), ('# keep\n', set(), set()))
        entry = render(HOME, 'NAS', BACKEND, 1000, 1000)
        result, active, absent = inspect_state(HOME, {'NAS': BACKEND}, {'NAS': entry},
                                               '# keep\n', Systemd(), [], {'blockdevices': []})
        self.assertIn(entry.line(), result)
        self.assertEqual((active, absent), (set(), set()))

    def test_foreign_active_and_persistent_refused(self):
        entry = render(HOME, 'NAS', BACKEND, 1000, 1000)
        mount = Mount('42', '0:31', '/', entry.target, 'nfs4', ('rw',), BACKEND['source'])
        for text, mounts in ((entry.line(), []), ('', [mount])):
            with self.assertRaises(ManifestError):
                inspect_state(HOME, {'NAS': BACKEND}, {'NAS': entry}, text, Systemd(),
                              mounts, {'blockdevices': []})

    def test_packages_selected(self):
        self.assertEqual(packages({'NAS': BACKEND, 'Other': {'kind': 'smb'},
                                   'Drive': {'kind': 'portable', 'filesystem': 'exfat'},
                                   'OneDrive': {'kind': 'sync'}, 'Backup': None}),
                         ['cifs-utils', 'exfatprogs', 'nfs-common'])

    def test_absent_optional_block(self):
        b = {'kind': 'portable', 'source': 'ABCD-1234', 'filesystem': 'exfat',
             'mountPolicy': 'on-demand', 'options': {}, 'dump': 0, 'passNo': 0}
        entry = render(HOME, 'ExternalSSD', b, 1000, 1000)
        result, active, absent = inspect_state(HOME, {'ExternalSSD': b}, {'ExternalSSD': entry},
                                               '', Systemd(), [], {'blockdevices': []})
        self.assertIn(entry.line(), result)
        self.assertEqual(absent, {'ExternalSSD'})


if __name__ == '__main__':
    unittest.main()
