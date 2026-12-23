"""Synthetic fstab adoption/migration planning and stale approval tests."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from fstab import Entry, MARKER
from manifest import ManifestError
from migration import approved, preview

HOME = '/home/jonas'
TARGET = HOME + '/Storage/Archive'
UUID = '11111111-1111-4111-8111-111111111111'
DESIRED = Entry('UUID=' + UUID, TARGET, 'ext4', 'defaults,nofail', 0, 2)
BASE = '# unrelated configuration\nUUID=other / ext4 defaults 0 1\n'


class MigrationTests(unittest.TestCase):
    def plan(self, text, active=(), desired=DESIRED):
        return preview(text, HOME, 'Archive', desired, active, {'LABEL=archive': UUID}.get)

    def test_adopt_preserves_exact_line(self):
        line = 'LABEL=archive  ' + TARGET + ' ext4 defaults,nofail 0 2 # keep comment\n'
        p = self.plan(BASE + line, [TARGET])
        self.assertEqual(p.operation, 'adopt')
        self.assertTrue(p.active)
        self.assertEqual(p.text, BASE + MARKER + 'Archive\n' + line)

    def test_adopt_policy_difference_refused(self):
        with self.assertRaises(ManifestError):
            self.plan(BASE + replace(DESIRED, options='defaults').line(), [TARGET])

    def test_migrate_only_selected_entry(self):
        old = replace(DESIRED, target='/mnt/archive', options='defaults')
        suffix = '# trailing comment\n'
        p = self.plan(BASE + old.line() + suffix)
        self.assertEqual(p.operation, 'migrate')
        self.assertTrue(p.policy_differs)
        self.assertEqual(p.text, BASE + MARKER + 'Archive\n' + DESIRED.line() + suffix)

    def test_active_and_overlapping_mounts_refused(self):
        text = BASE + replace(DESIRED, target='/mnt/archive').line()
        for active in (['/mnt/archive'], [TARGET], [TARGET + '/child'], ['/mnt/archive/child']):
            with self.subTest(active=active), self.assertRaises(ManifestError):
                self.plan(text, active)

    def test_system_and_duplicate_entries_refused(self):
        for text in (BASE + replace(DESIRED, target='/boot').line(),
                     BASE + DESIRED.line() + replace(DESIRED, target='/mnt/old').line(),
                     BASE + DESIRED.line() + Entry('UUID=foreign', TARGET, 'ext4', 'defaults').line()):
            with self.subTest(text=text), self.assertRaises(ManifestError):
                self.plan(text)

    def test_stale_approval(self):
        text = BASE + replace(DESIRED, target='/mnt/archive').line()
        p = self.plan(text)
        resolve = {'LABEL=archive': UUID}.get
        self.assertEqual(approved(text, HOME, 'Archive', DESIRED, [], resolve, p.approval), p.text)
        for changed in (text + '# external edit\n', text.replace('/mnt/archive', '/mnt/other')):
            with self.assertRaises(ManifestError):
                approved(changed, HOME, 'Archive', DESIRED, [], resolve, p.approval)

    def test_preserve_other_owned_entries_and_separate_home(self):
        other = Entry('UUID=other-data', HOME + '/Storage/Backup', 'ext4', 'defaults,nofail')
        prefix = BASE + 'UUID=home /home ext4 defaults 0 2\n' + MARKER + 'Backup\n' + other.line()
        old = replace(DESIRED, target='/mnt/archive')
        p = self.plan(prefix + old.line(), [other.target, '/home'])
        self.assertEqual(p.text, prefix + MARKER + 'Archive\n' + DESIRED.line())


if __name__ == '__main__':
    unittest.main()
