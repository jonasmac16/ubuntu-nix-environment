"""Mocked eject behavior; no physical devices or real systemd calls."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from activation import Action, ActivationError
from control import eject
from fstab import Entry
from manifest import ManifestError
from status import Mount

HOME = '/home/jonas'
TARGET = HOME + '/Storage/NAS'
SOURCE = 'nas.example.invalid:/data'
ENTRY = Entry(SOURCE, TARGET, 'nfs', 'defaults,nofail,x-systemd.automount')
ACTION = Action('NAS', ENTRY, {'kind': 'nfs', 'source': SOURCE}, 'nas.mount', 'nas.automount')
AUTO = Mount('1', '0:1', '/', TARGET, 'autofs', ('rw',))
MOUNT = Mount('2', '0:2', '/', TARGET, 'nfs4', ('rw',), SOURCE)


class Fake:
    def __init__(self, mounts, busy=False):
        self.mounts = list(mounts)
        self.calls = []
        self.busy = busy

    def show(self, unit):
        active = any((m.filesystem == 'autofs') == unit.endswith('.automount') for m in self.mounts)
        return {'ActiveState': 'active' if active else 'inactive'}

    def stop(self, unit):
        self.calls.append(unit)
        if self.busy and unit.endswith('.mount'):
            raise ActivationError('busy')
        self.mounts = [m for m in self.mounts if (m.filesystem == 'autofs') != unit.endswith('.automount')]


class EjectTests(unittest.TestCase):
    @patch('control.generated')
    def test_stop_trigger_before_mount(self, _):
        systemd = Fake([AUTO, MOUNT])
        self.assertTrue(eject(HOME, ACTION, systemd, lambda: systemd.mounts))
        self.assertEqual(systemd.calls, ['nas.automount', 'nas.mount'])
        self.assertEqual(systemd.mounts, [])

    @patch('control.generated')
    def test_busy_refuses_without_force(self, _):
        systemd = Fake([AUTO, MOUNT], busy=True)
        with self.assertRaises(ActivationError):
            eject(HOME, ACTION, systemd, lambda: systemd.mounts)
        self.assertEqual(systemd.mounts, [MOUNT])
        self.assertEqual(systemd.calls, ['nas.automount', 'nas.mount'])

    @patch('control.generated')
    def test_wrong_source_no_stop(self, _):
        wrong = Mount('2', '0:2', '/', TARGET, 'nfs4', ('rw',), 'wrong:/data')
        systemd = Fake([AUTO, wrong])
        with self.assertRaises(ManifestError):
            eject(HOME, ACTION, systemd, lambda: systemd.mounts)
        self.assertEqual(systemd.calls, [])


if __name__ == '__main__':
    unittest.main()
