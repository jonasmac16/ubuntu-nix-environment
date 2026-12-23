"""Synthetic runtime identity and network mount-table checks."""

import copy
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'storage'))
from manifest import HOSTS, ManifestError, load
from runtime_identity import merge, project, read
from status import Mount, classify, require_location

HOST = HOSTS[0]
HOME = '/home/jonas/Storage'
IDS = {'nas': 'nas.example.invalid:/export',
       'smb': '//files.example.invalid/Share',
       'ssh': 'reader@ssh.example.invalid:/data',
       'disk': 'ABCD-1234'}


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.manifest = load(ROOT / 'storage/locations.json')
        for name, backend in (
            ('NAS', {'kind': 'nfs', 'sourceRef': 'nas', 'nfsVersion': '4.2'}),
            ('Research', {'kind': 'smb', 'sourceRef': 'smb', 'credentialRef': 'auth', 'smbVersion': '3.1.1'}),
            ('Remote', {'kind': 'sshfs', 'sourceRef': 'ssh', 'credentialRef': 'key'}),
            ('ExternalSSD', {'kind': 'portable', 'filesystem': 'exfat', 'identityRef': 'disk'}),
        ):
            self.manifest['locations'][name] = {'backupExclude': True,
                                                'backends': [dict(backend, hosts=[HOST])]}
        self.metadata = project(self.manifest, HOST, IDS)

    def test_projection_and_binding(self):
        self.assertEqual(self.metadata['sources'], {'NAS': IDS['nas'], 'Research': IDS['smb'],
                                                    'Remote': IDS['ssh'], 'ExternalSSD': IDS['disk']})
        self.assertNotIn('credentialRef', str(self.metadata))
        self.assertEqual(merge(self.manifest, HOST, self.metadata)['ExternalSSD']['source'], IDS['disk'])
        for changed in (dict(self.metadata, host=HOSTS[1]), dict(self.metadata, manifestSha256='stale'),
                        dict(self.metadata, sources={}), dict(self.metadata, password='secret')):
            with self.assertRaises(ManifestError):
                merge(self.manifest, HOST, changed)

    def test_stale_manifest(self):
        changed = copy.deepcopy(self.manifest)
        changed['locations']['NAS']['backends'][0]['mountPolicy'] = 'always'
        with self.assertRaises(ManifestError):
            merge(changed, HOST, self.metadata)

    def test_runtime_file_permissions_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'identities.json'
            self.assertNotIn('source', read(self.manifest, HOST, path, os.getuid())['NAS'])
            path.write_text(json.dumps(self.metadata))
            path.chmod(0o644)
            self.assertEqual(read(self.manifest, HOST, path, os.getuid())['NAS']['source'], IDS['nas'])
            path.chmod(0o666)
            with self.assertRaises(ManifestError):
                read(self.manifest, HOST, path, os.getuid())
            path.unlink()
            other = Path(tmp) / 'other'
            other.write_text(json.dumps(self.metadata))
            path.symlink_to(other)
            with self.assertRaises(OSError):
                read(self.manifest, HOST, path, os.getuid())

    def test_network_identity_exact_source_and_type(self):
        effective = merge(self.manifest, HOST, self.metadata)
        for name, fs, source in (('NAS', 'nfs4', IDS['nas']), ('Research', 'cifs', IDS['smb']),
                                 ('Remote', 'fuse.sshfs', IDS['ssh'])):
            with self.subTest(name=name):
                mount = Mount('42', '0:30', '/', HOME + '/' + name, fs, ('rw',), source)
                self.assertEqual(classify(HOME, name, effective[name], [mount], [])[0],
                                 'mounted expected source')
                for bad in (replace(mount, source='wrong'), replace(mount, filesystem='ext4'),
                            replace(mount, root='/subdir')):
                    self.assertEqual(classify(HOME, name, effective[name], [bad], [])[0], 'wrong source')
                _, ok = require_location(HOME, name, effective[name], [mount], [],
                                         access=lambda *_: True, reread=lambda: [mount])
                self.assertTrue(ok)
                _, ok = require_location(HOME, name, effective[name], [mount], [],
                                         access=lambda *_: True, reread=lambda: [])
                self.assertFalse(ok)


if __name__ == '__main__':
    unittest.main()
