"""Mocked Vault transaction tests; no production Vault access."""

import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'storage'))
from enroll import plan_enrollment
from manifest import HOSTS, ManifestError, load
from transaction import snapshot
from vault_enroll import publish_pair, update_identity

UUID = '11111111-1111-4111-8111-111111111111'


class FakeVault:
    def encrypt(self, data):
        self.data = data
        return b'$ANSIBLE_VAULT;fixture-new\n'

    def read(self, path):
        return self.data


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load(ROOT / 'storage/locations.json')
        self.updated, _ = plan_enrollment(self.manifest, 'Archive', {'fstype': 'ext4', 'uuid': UUID},
                                          HOSTS[0], '/home/jonas', 'internal')
        self.data = {'unrelated': 'keep', 'storage_identities': {}}

    def test_identity_preserves_unrelated_and_rejects_replacement(self):
        new = update_identity(self.manifest, self.updated, self.data, 'Archive', UUID)
        self.assertEqual(new['unrelated'], 'keep')
        self.assertEqual(new['storage_identities']['drive-Archive'], UUID)
        self.assertEqual(update_identity(self.updated, self.updated, new, 'Archive', UUID), new)
        with self.assertRaises(ManifestError):
            update_identity(self.updated, self.updated, new, 'Archive', '22222222-2222-4222-8222-222222222222')

    def test_encrypted_publication_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'secrets.vault'
            old = b'$ANSIBLE_VAULT;fixture-old\n'
            path.write_bytes(old)
            expected = snapshot(path, os.getuid())
            def fail():
                self.assertEqual(path.read_bytes(), b'$ANSIBLE_VAULT;fixture-new\n')
                raise ValueError('fixture failure')
            with self.assertRaises(ValueError):
                publish_pair(path, expected, FakeVault(), self.data, fail, lambda: None, lambda: True)
            self.assertEqual(path.read_bytes(), old)
            self.assertTrue(publish_pair(path, snapshot(path, os.getuid()), FakeVault(),
                                         self.data, lambda: True, lambda: None, lambda: True))
            self.assertEqual(path.read_bytes(), b'$ANSIBLE_VAULT;fixture-new\n')

    def test_uncertain_manifest_retains_ciphertext(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'secrets.vault'
            path.write_bytes(b'$ANSIBLE_VAULT;fixture-old\n')
            def fail():
                raise OSError('fixture fsync failure')
            with self.assertRaises(ManifestError):
                publish_pair(path, snapshot(path, os.getuid()), FakeVault(), self.data,
                             fail, lambda: None, lambda: False)
            self.assertEqual(path.read_bytes(), b'$ANSIBLE_VAULT;fixture-new\n')

    def test_stale_vault_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'secrets.vault'
            path.write_bytes(b'$ANSIBLE_VAULT;fixture-old\n')
            expected = snapshot(path, os.getuid())
            path.write_bytes(b'$ANSIBLE_VAULT;other\n')
            with self.assertRaises(ManifestError):
                publish_pair(path, expected, FakeVault(), self.data, lambda: True, lambda: None, lambda: True)


if __name__ == '__main__':
    unittest.main()
