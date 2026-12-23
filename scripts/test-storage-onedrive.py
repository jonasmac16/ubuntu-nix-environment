"""Read-only OneDrive migration gate tests with disposable paths."""

import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from onedrive_guard import MigrationError, check_migration


class OneDriveGuardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.root = self.home / 'Storage'
        self.root.mkdir(mode=0o755)
        self.target = self.root / 'OneDrive'
        self.target.mkdir(mode=0o700)
        self.marker = self.home / 'approval'
        self.marker.write_text(f'laptop-xps\n{self.target}\n')
        self.marker.chmod(0o600)
        self.config = self.home / '.config/onedrive/config'
        self.expected = self.home / 'expected'
        self.expected.write_text('sync_dir = "~/Storage/OneDrive"\n')

    def check(self, mounts=()):
        check_migration(self.home, self.marker, self.config, self.expected,
                        'laptop-xps', os.getuid(), mounts, root_uid=os.getuid())

    def test_ready_without_creating_config(self):
        self.check()
        self.assertFalse(self.config.parent.exists())

    def test_disabled_anchor(self):
        self.target.chmod(0o555)
        with self.assertRaises(MigrationError):
            self.check()

    def test_wrong_or_missing_approval(self):
        self.marker.write_text('other host\n')
        with self.assertRaises(MigrationError):
            self.check()
        self.marker.unlink()
        with self.assertRaises(FileNotFoundError):
            self.check()

    def test_unmanaged_config_preserved(self):
        self.config.parent.mkdir(parents=True)
        self.config.write_text('existing settings')
        with self.assertRaises(MigrationError):
            self.check()
        self.assertEqual(self.config.read_text(), 'existing settings')

    def test_symlink_refused(self):
        self.target.rmdir()
        self.target.symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(MigrationError):
            self.check()

    def test_mounts_refused_without_access(self):
        for path, fs in ((self.root, 'ext4'), (self.target, 'nfs'),
                         (self.target / 'child', 'ext4'), (self.home, 'autofs')):
            with self.subTest(path=path), self.assertRaises(MigrationError):
                self.check([(path, fs)])
        self.check([(self.root / 'NAS', 'autofs')])


if __name__ == '__main__':
    unittest.main()
