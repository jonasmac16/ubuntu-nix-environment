"""Disposable directory fixtures, never production paths or mounts."""

import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from anchors import AnchorError, directory, provision


class AnchorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.root = self.home / 'Storage'
        self.owner = (os.getuid(), os.getgid())
        self.names = ['NAS', 'OneDrive', 'ExternalSSD']

    def apply(self, check=False, mounts=(), sync_names=()):
        with directory(str(self.home)) as fd:
            return provision(fd, str(self.home), self.names, check=check,
                             read_mounts=lambda: mounts, owner=self.owner,
                             sync_names=sync_names, sync_owner=self.owner)

    def test_check_mode_and_idempotence(self):
        self.assertTrue(self.apply(check=True))
        self.assertFalse(self.root.exists())
        self.assertTrue(self.apply())
        self.assertFalse(self.apply())
        self.assertFalse(self.apply(check=True))
        self.assertEqual(stat.S_IMODE(self.root.stat().st_mode), 0o755)
        for name in self.names:
            self.assertEqual(stat.S_IMODE((self.root / name).stat().st_mode), 0o555)

    def test_symlink_root_refused(self):
        other = self.home / 'other'
        other.mkdir()
        self.root.symlink_to(other, target_is_directory=True)
        with self.assertRaises(OSError):
            self.apply()
        self.assertEqual(list(other.iterdir()), [])

    def test_symlink_anchor_refused_before_creation(self):
        self.root.mkdir(mode=0o755)
        other = self.home / 'other'
        other.mkdir()
        (self.root / 'OneDrive').symlink_to(other, target_is_directory=True)
        with self.assertRaises(OSError):
            self.apply()
        self.assertFalse((self.root / 'NAS').exists())
        self.assertEqual(list(other.iterdir()), [])

    def test_nonempty_anchor_refused(self):
        self.root.mkdir(mode=0o755)
        anchor = self.root / 'OneDrive'
        anchor.mkdir()
        (anchor / 'data').write_text('preserve')
        anchor.chmod(0o555)
        with self.assertRaises(AnchorError):
            self.apply()
        self.assertEqual((anchor / 'data').read_text(), 'preserve')
        self.assertFalse((self.root / 'NAS').exists())
        anchor.chmod(0o755)

    def test_existing_writable_anchor_not_repaired(self):
        self.root.mkdir(mode=0o755)
        anchor = self.root / 'NAS'
        anchor.mkdir(mode=0o755)
        with self.assertRaises(AnchorError):
            self.apply()
        self.assertEqual(stat.S_IMODE(anchor.stat().st_mode), 0o755)

    def test_mount_and_autofs_refused(self):
        for mounts in ([(str(self.root), 'ext4')], [(str(self.root / 'NAS'), 'autofs')],
                       [(str(self.home), 'autofs')]):
            with self.subTest(mounts=mounts), self.assertRaises(AnchorError):
                self.apply(mounts=mounts)
            self.assertFalse(self.root.exists())

    def test_separate_home_mount_allowed(self):
        self.assertTrue(self.apply(mounts=[(str(self.home), 'ext4')]))

    def test_enabled_sync_root_and_disabled_neighbors(self):
        self.assertTrue(self.apply(check=True, sync_names=['OneDrive']))
        self.assertFalse(self.root.exists())
        self.assertTrue(self.apply(sync_names=['OneDrive']))
        self.assertEqual(stat.S_IMODE((self.root / 'OneDrive').stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.root / 'NAS').stat().st_mode), 0o555)
        (self.root / 'OneDrive' / 'existing').write_text('preserve')
        self.assertFalse(self.apply(sync_names=['OneDrive']))
        self.assertEqual((self.root / 'OneDrive' / 'existing').read_text(), 'preserve')
        with self.assertRaises(AnchorError):
            self.apply()
        self.assertEqual((self.root / 'OneDrive' / 'existing').read_text(), 'preserve')

    def test_convert_only_empty_protected_anchor(self):
        self.apply()
        self.assertTrue(self.apply(check=True, sync_names=['OneDrive']))
        self.assertEqual(stat.S_IMODE((self.root / 'OneDrive').stat().st_mode), 0o555)
        self.assertTrue(self.apply(sync_names=['OneDrive']))
        self.assertEqual(stat.S_IMODE((self.root / 'OneDrive').stat().st_mode), 0o700)

    def test_nonempty_protected_sync_anchor_refused(self):
        self.apply()
        target = self.root / 'OneDrive'
        target.chmod(0o755)
        (target / 'existing').write_text('preserve')
        target.chmod(0o555)
        with self.assertRaises(AnchorError):
            self.apply(sync_names=['OneDrive'])
        self.assertEqual((target / 'existing').read_text(), 'preserve')
        target.chmod(0o755)


if __name__ == '__main__':
    unittest.main()
