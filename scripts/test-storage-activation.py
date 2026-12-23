"""Mocked systemd network activation; no real unit or mount operations."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from activation import ActivationError, actions, activate, stop_attempted
from fstab import render
from manifest import ManifestError
from status import Mount

HOME = '/home/jonas'
NAME = 'NAS'
TARGET = HOME + '/Storage/' + NAME
BACKEND = {'kind': 'nfs', 'source': 'nas.example.invalid:/data', 'nfsVersion': '4.2',
           'mountPolicy': 'on-demand', 'options': {}}


class FakeSystemd:
    def __init__(self, action):
        self.action = action
        self.calls = []
        self.mounts = []
        self.fail = False
        self.units = {}
        for unit in (action.mount, action.automount):
            if unit:
                self.units[unit] = {'LoadState': 'loaded', 'SourcePath': '/etc/fstab',
                                    'FragmentPath': '/run/systemd/generator/' + unit,
                                    'DropInPaths': '', 'Where': TARGET, 'ActiveState': 'inactive',
                                    'Type': action.entry.filesystem, 'What': action.entry.source,
                                    'Options': action.entry.options}

    def show(self, unit):
        return self.units[unit]

    def reload(self):
        self.calls.append('reload')

    def start(self, unit):
        self.calls.append(('start', unit))
        if self.fail:
            raise ActivationError('fixture failure')
        self.units[unit]['ActiveState'] = 'active'
        if unit == self.action.automount:
            self.mounts.append(Mount('41', '0:30', '/', TARGET, 'autofs', ('rw',), 'systemd-1'))
        else:
            self.mounts.append(Mount('42', '0:31', '/', TARGET, 'nfs4', ('rw',), BACKEND['source']))

    def stop(self, unit):
        self.calls.append(('stop', unit))
        self.units[unit]['ActiveState'] = 'inactive'
        self.mounts = [m for m in self.mounts if (m.filesystem != 'autofs') == (unit == self.action.automount)]


class ActivationTests(unittest.TestCase):
    def setup_action(self, policy='on-demand'):
        backend = dict(BACKEND, mountPolicy=policy)
        entry = render(HOME, NAME, backend, 1000, 1000)
        plan = actions(HOME, {NAME: entry}, {NAME: backend},
                       escape=lambda _, suffix: 'home-jonas-Storage-NAS.' + suffix)
        return plan, FakeSystemd(plan[0])

    def test_on_demand_only_arms_and_repeat_noop(self):
        plan, systemd = self.setup_action()
        attempted = activate(HOME, plan, systemd, lambda: systemd.mounts, changed=True)
        self.assertEqual(systemd.calls, ['reload', ('start', plan[0].automount)])
        self.assertEqual(attempted, plan)
        self.assertEqual(activate(HOME, plan, systemd, lambda: systemd.mounts), [])
        self.assertEqual(len(systemd.calls), 2)

    def test_always_starts_mount_only(self):
        plan, systemd = self.setup_action('always')
        activate(HOME, plan, systemd, lambda: systemd.mounts, changed=True)
        self.assertEqual(systemd.calls, ['reload', ('start', plan[0].mount)])

    def test_foreign_unit_and_wrong_options_refused(self):
        for key, value in (('SourcePath', '/etc/other'), ('DropInPaths', '/etc/override'),
                           ('Options', 'defaults'), ('What', 'wrong.example.invalid:/data')):
            plan, systemd = self.setup_action()
            systemd.units[plan[0].mount][key] = value
            with self.assertRaises(ActivationError) as caught:
                activate(HOME, plan, systemd, lambda: systemd.mounts)
            self.assertEqual(caught.exception.attempted, ())
            self.assertEqual(systemd.calls, [])

    def test_failed_start_and_rollback(self):
        plan, systemd = self.setup_action()
        systemd.fail = True
        with self.assertRaises(ActivationError) as caught:
            activate(HOME, plan, systemd, lambda: systemd.mounts)
        self.assertEqual(caught.exception.attempted, tuple(plan))
        stop_attempted(HOME, caught.exception.attempted, systemd, lambda: systemd.mounts)
        self.assertEqual(systemd.calls, [('start', plan[0].automount)])

    def test_rollback_does_not_unmount_accessed_automount(self):
        plan, systemd = self.setup_action()
        attempted = activate(HOME, plan, systemd, lambda: systemd.mounts)
        systemd.mounts.append(Mount('42', '0:31', '/', TARGET, 'nfs4', ('rw',), BACKEND['source']))
        with self.assertRaises(ManifestError):
            stop_attempted(HOME, attempted, systemd, lambda: systemd.mounts)
        self.assertEqual(systemd.calls[-1], ('stop', plan[0].automount))
        self.assertTrue(systemd.mounts)


if __name__ == '__main__':
    unittest.main()
