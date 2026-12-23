"""Disposable fstab transaction and mocked activation/rollback tests."""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from activation import ActivationError
from network_transaction import ApplyError, converge
from transaction import snapshot


class Systemd:
    def __init__(self):
        self.reloads = 0

    def reload(self):
        self.reloads += 1


class TransactionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.path = root / 'fstab'
        self.path.write_bytes(b'# original\n')
        self.backups = root / 'backups'
        self.backups.mkdir(mode=0o700)
        self.owner = os.getuid()
        self.before = snapshot(self.path, self.owner)
        self.candidate = self.before.content + b'# fixture network entry\n'
        self.systemd = Systemd()

    def apply(self, check=False, verify=lambda _: None, revalidate=lambda: None):
        return converge('/home/jonas', [], self.path, self.before, self.candidate,
                        self.backups, verify, revalidate, self.systemd, lambda: [],
                        check=check, owner=self.owner)

    def test_check_mode_read_only(self):
        with patch('network_transaction.activate') as start:
            self.assertTrue(self.apply(check=True))
            start.assert_not_called()
        self.assertEqual(snapshot(self.path, self.owner), self.before)
        self.assertEqual(list(self.backups.iterdir()), [])

    def test_publish_then_activate(self):
        def start(*_, **kwargs):
            self.assertTrue(kwargs['changed'])
            self.assertEqual(self.path.read_bytes(), self.candidate)
            return []
        with patch('network_transaction.activate', side_effect=start):
            self.assertTrue(self.apply())
        self.assertEqual(self.path.read_bytes(), self.candidate)

    def test_validation_failure_preserves_original(self):
        def reject(_):
            raise ValueError('fixture invalid')
        with self.assertRaises(ApplyError) as caught:
            self.apply(verify=reject)
        self.assertFalse(caught.exception.recovery_required)
        self.assertEqual(snapshot(self.path, self.owner), self.before)

    def test_failed_activation_restores_fstab(self):
        error = ActivationError('fixture failure')
        error.attempted = ('fixture-unit',)
        with patch('network_transaction.activate', side_effect=error), \
                patch('network_transaction.stop_attempted') as stop:
            with self.assertRaises(ApplyError) as caught:
                self.apply()
            stop.assert_called_once()
        self.assertFalse(caught.exception.recovery_required)
        self.assertEqual(self.path.read_bytes(), self.before.content)
        self.assertEqual(self.systemd.reloads, 1)

    def test_busy_rollback_retains_candidate(self):
        error = ActivationError('fixture failure')
        error.attempted = ('fixture-unit',)
        with patch('network_transaction.activate', side_effect=error), \
                patch('network_transaction.stop_attempted', side_effect=ValueError('busy')):
            with self.assertRaises(ApplyError) as caught:
                self.apply()
        self.assertTrue(caught.exception.recovery_required)
        self.assertEqual(self.path.read_bytes(), self.candidate)

    def test_external_edit_not_overwritten(self):
        def fail(*_, **kwargs):
            self.path.write_bytes(b'# later administrator edit\n')
            raise ActivationError('fixture failure')
        with patch('network_transaction.activate', side_effect=fail):
            with self.assertRaises(ApplyError) as caught:
                self.apply()
        self.assertTrue(caught.exception.recovery_required)
        self.assertEqual(self.path.read_bytes(), b'# later administrator edit\n')


if __name__ == '__main__':
    unittest.main()
