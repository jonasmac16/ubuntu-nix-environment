"""Disposable credential store and read-only preflight tests."""

import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'storage'))
from credential_store import inspect_bundle, publish_bundle, verify_ssh_bytes
from manifest import HOSTS, ManifestError, load
from preflight import prepare

OWNER = (os.getuid(), os.getgid())


class CredentialTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.files = {'smb': b'username=fixture\npassword=fixture\n'}

    def publish(self, files=None, check=False):
        return publish_bundle(self.base, 'NAS', self.files if files is None else files,
                              check=check, owner=OWNER)

    def test_check_and_private_publication(self):
        self.assertTrue(self.publish(check=True))
        self.assertEqual(list(self.base.iterdir()), [])
        self.assertTrue(self.publish())
        target = self.base / 'NAS'
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((target / 'smb').stat().st_mode), 0o600)
        self.assertFalse(self.publish())
        self.assertFalse(self.publish(check=True))

    def test_rotation_and_foreign_state_refused(self):
        self.publish()
        with self.assertRaises(ManifestError):
            self.publish({'smb': b'new'})
        self.assertEqual((self.base / 'NAS/smb').read_bytes(), self.files['smb'])
        (self.base / 'NAS/smb').chmod(0o644)
        with self.assertRaises(ManifestError):
            self.publish()

    def test_symlink_and_failed_validation(self):
        (self.base / 'NAS').symlink_to(self.base, target_is_directory=True)
        with self.assertRaises(ManifestError):
            self.publish()
        (self.base / 'NAS').unlink()
        def reject(*_):
            raise ManifestError('invalid fixture')
        with self.assertRaises(ManifestError):
            publish_bundle(self.base, 'NAS', {'identity': b'key', 'known_hosts': b'host'},
                           owner=OWNER, verify=reject)
        self.assertEqual(list(self.base.iterdir()), [])

    def test_real_ephemeral_ssh_key_validation(self):
        # Generated test-only key, never used for authentication or a mount.
        key = self.base / 'fixture-key'
        subprocess.run(['/usr/bin/ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        known = b'fixture.example.invalid ' + b' '.join(key.with_suffix('.pub').read_bytes().split()[:2]) + b'\n'
        verify_ssh_bytes(key.read_bytes(), known)
        with self.assertRaises(ManifestError):
            verify_ssh_bytes(b'not a key', known)

    def test_prepare_selected_host_and_disabled(self):
        manifest = load(ROOT / 'storage/locations.json')
        entries, bundles, metadata = prepare(manifest, HOSTS[0], '/home/jonas', 1000, 1000, {}, {})
        self.assertEqual((entries, bundles, metadata['sources']), ({}, {}, {}))
        manifest['locations']['NAS']['backends'] = [
            {'kind': 'smb', 'hosts': [HOSTS[0]], 'sourceRef': 'nas',
             'credentialRef': 'auth', 'smbVersion': '3.1.1'}]
        identities = {'nas': '//nas.example.invalid/Share'}
        with self.assertRaises(ManifestError):
            prepare(manifest, HOSTS[0], '/home/jonas', 1000, 1000, identities, {})
        entries, bundles, metadata = prepare(manifest, HOSTS[0], '/home/jonas', 1000, 1000,
                                             identities, {'auth': {'username': 'fixture', 'password': 'fixture'}})
        self.assertEqual(entries['NAS'].filesystem, 'cifs')
        self.assertEqual(bundles['NAS'], self.files)
        self.assertEqual(metadata['sources'], {'NAS': identities['nas']})
        self.assertEqual(prepare(manifest, HOSTS[1], '/home/jonas', 1000, 1000, identities, {})[:2], ({}, {}))


if __name__ == '__main__':
    unittest.main()
