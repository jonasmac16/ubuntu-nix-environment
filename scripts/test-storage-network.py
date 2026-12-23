"""Synthetic protocol and credential planning; no real credentials or mounts."""

import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'storage'))
from manifest import HOSTS, ManifestError, load, validate
from fstab import candidate, parse, render, source_key
from migration import preview
from network import credential_files, credential_paths

HOME = '/home/jonas'
SMB = {'kind': 'smb', 'hosts': [HOSTS[0]], 'sourceRef': 'fixture-smb',
       'credentialRef': 'fixture-smb-auth', 'smbVersion': '3.1.1'}
SSH = {'kind': 'sshfs', 'hosts': [HOSTS[1]], 'sourceRef': 'fixture-ssh',
       'credentialRef': 'fixture-ssh-auth'}
IDS = {'fixture-smb': '//NAS.example.invalid/Research Data',
       'fixture-ssh': 'reader@ssh.example.invalid:/research data'}
# Deliberately invalid cryptographic material: tests check serialization
# only. Never use these fixture strings as real keys.
KEY = '-----BEGIN OPENSSH PRIVATE KEY-----\nfixture\n-----END OPENSSH PRIVATE KEY-----\n'
KNOWN = 'ssh.example.invalid ssh-ed25519 Zml4dHVyZQ==\n'
CREDS = {'fixture-smb-auth': {'username': 'fixture', 'password': 'fixture,=value'},
         'fixture-ssh-auth': {'privateKey': KEY, 'knownHosts': KNOWN}}


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load(ROOT / 'storage/locations.json')
        self.manifest['locations']['Research']['backends'] = [copy.deepcopy(SMB), copy.deepcopy(SSH)]

    def resolved(self):
        return validate(self.manifest, IDS)

    def test_host_selection_and_public_references(self):
        public = validate(self.manifest)
        self.assertNotIn('source', public[HOSTS[0]]['Research'])
        self.assertNotIn('source', public[HOSTS[1]]['Research'])
        effective = self.resolved()
        self.assertEqual(effective[HOSTS[0]]['Research']['source'], '//nas.example.invalid/Research Data')
        self.assertEqual(effective[HOSTS[1]]['Research']['source'], IDS['fixture-ssh'])
        self.assertIsNone(effective[HOSTS[2]]['Research'])

    def test_render_secure_protocol_options(self):
        for host, fs in ((HOSTS[0], 'cifs'), (HOSTS[1], 'fuse.sshfs')):
            backend = self.resolved()[host]['Research']
            entry = render(HOME, 'Research', backend, 1000, 1000)
            self.assertEqual(entry.filesystem, fs)
            opts = entry.options.split(',')
            for flag in ('nofail', '_netdev', 'nosuid', 'nodev', 'x-systemd.automount'):
                self.assertIn(flag, opts)
            self.assertNotIn('fixture,=value', entry.line())
            self.assertEqual(parse(entry.line())[1][0].entry, entry)
            if fs == 'cifs':
                self.assertIn('seal', opts)
                self.assertIn('vers=3.1.1', opts)
                self.assertIn('credentials=' + credential_paths('Research', 'smb')['credentials'], opts)
            else:
                for flag in ('StrictHostKeyChecking=yes', 'BatchMode=yes', 'allow_other',
                             'default_permissions', 'IdentityAgent=none'):
                    self.assertIn(flag, opts)

    def test_invalid_endpoints_redacted(self):
        for ref, bad in (('fixture-smb', '//user:password@server/share'),
                         ('fixture-smb', '//server/../share'), ('fixture-smb', '//server/share,ro'),
                         ('fixture-ssh', 'user@server:/../data'), ('fixture-ssh', 'user@server:relative'),
                         ('fixture-ssh', '-oProxyCommand@server:/data')):
            with self.subTest(ref=ref), self.assertRaises(ManifestError) as caught:
                validate(self.manifest, dict(IDS, **{ref: bad}))
            self.assertNotIn(bad, str(caught.exception))

    def test_invalid_protocol_fields(self):
        for changes in ({'smbVersion': '1.0'}, {'credentialRef': '../secret'},
                        {'password': 'fixture'}, {'options': {'nosuid': False}}):
            with self.subTest(changes=changes), self.assertRaises(ManifestError):
                manifest = copy.deepcopy(self.manifest)
                manifest['locations']['Research']['backends'][0].update(changes)
                validate(manifest)
        self.manifest['locations']['Nextcloud']['backends'] = [
            {'kind': 'sync', 'hosts': 'all-personal', 'client': 'nextcloud'}]
        with self.assertRaises(ManifestError):
            validate(self.manifest)

    def test_credential_files_and_redaction(self):
        effective = self.resolved()
        smb = effective[HOSTS[0]]['Research']
        ssh = effective[HOSTS[1]]['Research']
        files = credential_files('Research', smb, CREDS)
        self.assertEqual(list(files.values()), [b'username=fixture\npassword=fixture,=value\n'])
        self.assertEqual(set(credential_files('Research', ssh, CREDS).values()), {KEY.encode(), KNOWN.encode()})
        for backend, item in ((smb, {'username': 'x', 'password': 'secret\nusername=bad'}),
                              (ssh, {'privateKey': KEY, 'knownHosts': KNOWN.replace('ssh.example.invalid', '*')})):
            with self.subTest(kind=backend['kind']), self.assertRaises(ManifestError) as caught:
                credential_files('Research', backend, {backend['credentialRef']: item})
            self.assertNotIn('secret', str(caught.exception))
        with self.assertRaises(ManifestError):
            credential_files('Research', smb, {})

    def test_duplicate_source_and_migration_preview(self):
        backend = self.resolved()[HOSTS[0]]['Research']
        entry = render(HOME, 'Research', backend, 1000, 1000)
        old = entry.line().replace(HOME + '/Storage/Research', '/mnt/old')
        with self.assertRaises(ManifestError):
            candidate(old, HOME, {'Research': entry}, [], lambda _: None)
        p = preview(old, HOME, 'Research', entry, [], lambda _: None)
        self.assertEqual(p.operation, 'migrate')
        self.assertEqual(source_key(parse(p.text)[1][0].entry, lambda _: None),
                         source_key(entry, lambda _: None))
        self.manifest['locations']['NAS']['backends'] = [dict(SMB, sourceRef='alias')]
        with self.assertRaises(ManifestError):
            validate(self.manifest, dict(IDS, alias='//nas.example.invalid/research data'))


if __name__ == '__main__':
    unittest.main()
