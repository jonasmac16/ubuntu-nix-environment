"""Mount-table fixtures; no access to real devices or network mounts."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from status import Mount, classify, parse_mounts, require_location

ROOT = '/home/test user/Storage'
TARGET = ROOT + '/Archive'
BACKEND = {'kind': 'internal', 'filesystem': 'ext4', 'source': 'fixture-uuid'}
DEVICE = {'uuid': 'fixture-uuid', 'maj:min': '8:1', 'fstype': 'ext4'}
MOUNT = Mount('42', '8:1', '/', TARGET, 'ext4', ('rw',), '/dev/sda1')
AUTOFS = Mount('41', '0:30', '/', TARGET, 'autofs', ('rw',))


class StatusTests(unittest.TestCase):
    def classify(self, mounts=(), devices=(DEVICE,), backend=BACKEND):
        return classify(ROOT, 'Archive', backend, mounts, devices)[0]

    def test_mountinfo_escape(self):
        text = r'42 10 8:1 / /home/test\040user/Storage/Archive rw - ext4 /dev/sda1 rw'
        self.assertEqual(parse_mounts(text), [MOUNT])

    def test_unconfigured_absent_and_armed(self):
        self.assertEqual(self.classify(backend=None), 'unconfigured')
        self.assertEqual(self.classify(), 'absent')
        self.assertEqual(self.classify([AUTOFS]), 'automount armed')
        self.assertEqual(self.classify([MOUNT], backend=None), 'wrong source')

    def test_exact_identity_and_autofs_stack(self):
        self.assertEqual(self.classify([MOUNT]), 'mounted expected source')
        self.assertEqual(self.classify([AUTOFS, MOUNT]), 'mounted expected source')
        for changed in (replace(MOUNT, device='8:2'), replace(MOUNT, filesystem='nfs'),
                        replace(MOUNT, root='/subdir')):
            self.assertEqual(self.classify([changed]), 'wrong source')
        self.assertEqual(self.classify([MOUNT], devices=[]), 'identity unavailable')
        self.assertEqual(self.classify([MOUNT], devices=[DEVICE, DEVICE]), 'identity unavailable')

    def test_unresolved_identity_and_sync(self):
        self.assertEqual(self.classify([MOUNT], backend={'kind': 'nfs'}), 'identity unavailable')
        self.assertEqual(self.classify([MOUNT], backend={'kind': 'portable', 'filesystem': 'ext4'}),
                         'identity unavailable')
        self.assertEqual(self.classify(backend={'kind': 'sync'}), 'sync configured (unverified)')

    def test_overlapping_mount(self):
        for foreign in (replace(MOUNT, target=ROOT), replace(MOUNT, target=TARGET + '/child'),
                        replace(AUTOFS, target='/home/test user')):
            self.assertEqual(self.classify([foreign, MOUNT]), 'wrong source or overlapping mount')

    def test_require_never_accesses_absent_or_wrong_mount(self):
        def forbidden(*_):
            self.fail('guard accessed an unverified target')
        for mounts in ([], [AUTOFS], [replace(MOUNT, device='8:2')]):
            _, ok = require_location(ROOT, 'Archive', BACKEND, mounts, [DEVICE], access=forbidden)
            self.assertFalse(ok)

    def test_require_access_and_stale_state(self):
        for allowed, current, expected in ((True, [MOUNT], True), (False, [MOUNT], False),
                                           (True, [], False), (True, [MOUNT, replace(MOUNT, id='43')], False)):
            with self.subTest(allowed=allowed, current=current):
                _, ok = require_location(ROOT, 'Archive', BACKEND, [MOUNT], [DEVICE],
                                         access=lambda *_: allowed, reread=lambda: current)
                self.assertEqual(ok, expected)


if __name__ == '__main__':
    unittest.main()
