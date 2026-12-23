"""Exercise fstab publication and rollback using only disposable files."""

import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from transaction import TransactionError, publish, snapshot


class TransactionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'fstab'
        self.path.write_bytes(b'# unrelated configuration\n')
        self.path.chmod(0o644)
        self.backups = self.root / 'backups'
        self.backups.mkdir(mode=0o700)
        self.owner = os.getuid()
        self.old = snapshot(self.path, self.owner)
        self.new = self.old.content + b'# synthetic managed entry\n'

    def publish(self, expected=None, content=None, verify=lambda _: None):
        return publish(self.path, expected or self.old,
                       self.new if content is None else content,
                       self.backups, verify, owner=self.owner)

    def test_publish_and_rollback(self):
        checked = []
        result, backup = self.publish(verify=lambda path: checked.append(path.read_bytes()))
        self.assertEqual(checked, [self.new])
        self.assertEqual(result.content, self.new)
        self.assertEqual(backup.read_bytes(), self.old.content)
        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o644)
        restored, _ = self.publish(result, self.old.content)
        self.assertEqual(restored.content, self.old.content)

    def test_noop(self):
        result, backup = self.publish(content=self.old.content)
        self.assertEqual(result, self.old)
        self.assertIsNone(backup)
        self.assertEqual(list(self.backups.iterdir()), [])

    def test_validation_failure(self):
        def reject(_):
            raise TransactionError('candidate invalid')
        with self.assertRaises(TransactionError):
            self.publish(verify=reject)
        self.assertEqual(snapshot(self.path, self.owner), self.old)
        self.assertEqual(list(self.backups.iterdir()), [])
        self.assertEqual(list(self.root.glob('.storage-fstab-*')), [])

    def test_stale_before_or_during_verification(self):
        def external_edit(_):
            self.path.write_bytes(b'# concurrent administrator edit\n')
        with self.assertRaises(TransactionError):
            self.publish(verify=external_edit)
        self.assertEqual(self.path.read_bytes(), b'# concurrent administrator edit\n')
        with self.assertRaises(TransactionError):
            self.publish()

    def test_rollback_refuses_later_edit(self):
        result, _ = self.publish()
        self.path.write_bytes(b'# later administrator edit\n')
        with self.assertRaises(TransactionError):
            self.publish(result, self.old.content)
        self.assertEqual(self.path.read_bytes(), b'# later administrator edit\n')

    def test_symlink_hardlink_and_insecure_backup_refused(self):
        alias = self.root / 'alias'
        alias.symlink_to(self.path)
        with self.assertRaises(OSError):
            snapshot(alias, self.owner)
        alias.unlink()
        os.link(self.path, alias)
        with self.assertRaises(TransactionError):
            snapshot(self.path, self.owner)
        alias.unlink()
        self.backups.chmod(0o755)
        with self.assertRaises(TransactionError):
            self.publish()


if __name__ == '__main__':
    unittest.main()
