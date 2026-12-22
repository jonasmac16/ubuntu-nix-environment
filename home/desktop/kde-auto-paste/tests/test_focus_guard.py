import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from support.focus_guard import FocusGuard


def window(window_id, resource_class="org.example.Editor"):
    return {"internalId": window_id, "resourceClass": resource_class}


def is_source(candidate):
    return bool(candidate and candidate["resourceClass"] in {
        "org.kde.plasmashell",
        "org.kde.plasma.emojier",
    })


class FocusGuardTests(unittest.TestCase):
    def test_records_the_window_that_was_active_when_picker_opened(self):
        guard = FocusGuard()
        target = window("editor-1")
        picker = window("klipper-1", "org.kde.plasmashell")

        guard.observe(target, is_source)
        guard.observe(picker, is_source)

        self.assertEqual(guard.target_for(picker), target)

    def test_later_focus_changes_never_replace_the_original_target(self):
        guard = FocusGuard()
        original = window("editor-1")
        picker = window("klipper-1", "org.kde.plasmashell")
        unrelated = window("mail-1")

        guard.observe(original, is_source)
        guard.observe(picker, is_source)
        guard.observe(None, is_source)
        guard.observe(unrelated, is_source)

        self.assertEqual(guard.target_for(picker), original)

    def test_fails_closed_when_no_pre_picker_target_was_observed(self):
        guard = FocusGuard()
        picker = window("emoji-1", "org.kde.plasma.emojier")

        guard.observe(picker, is_source)

        self.assertIsNone(guard.target_for(picker))

    def test_does_not_return_target_for_a_different_picker_instance(self):
        guard = FocusGuard()
        target = window("editor-1")
        first_picker = window("klipper-1", "org.kde.plasmashell")
        second_picker = window("emoji-2", "org.kde.plasma.emojier")

        guard.observe(target, is_source)
        guard.observe(first_picker, is_source)

        self.assertIsNone(guard.target_for(second_picker))

    def test_next_picker_captures_the_new_frontmost_application(self):
        guard = FocusGuard()
        first_target = window("editor-1")
        first_picker = window("klipper-1", "org.kde.plasmashell")
        second_target = window("browser-1")
        second_picker = window("emoji-2", "org.kde.plasma.emojier")

        guard.observe(first_target, is_source)
        guard.observe(first_picker, is_source)
        guard.observe(second_target, is_source)
        guard.observe(second_picker, is_source)

        self.assertEqual(guard.target_for(second_picker), second_target)


if __name__ == "__main__":
    unittest.main()
