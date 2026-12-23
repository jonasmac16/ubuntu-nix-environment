"""Fail-closed tracking of the application that opened a clipboard picker."""

from copy import deepcopy


class FocusGuard:
    """Retain the pre-picker destination and never replace it with a later window."""

    def __init__(self):
        self.active_window = None
        self.last_non_source_window = None
        self.source_window_id = None
        self.source_target = None

    def observe(self, window, is_source):
        """Observe KWin focus changes and snapshot the target on picker activation."""
        previous = self.active_window

        if window and is_source(window):
            source_id = window.get("internalId")
            if source_id and (not previous or not is_source(previous)
                              or source_id != self.source_window_id):
                candidate = previous if previous and not is_source(previous) else self.last_non_source_window
                self.source_window_id = source_id
                self.source_target = deepcopy(candidate) if candidate else None
        elif window:
            self.last_non_source_window = deepcopy(window)

        self.active_window = deepcopy(window) if window else None

    def target_for(self, source_window):
        """Return the remembered target only for the exact active picker instance."""
        if not source_window or source_window.get("internalId") != self.source_window_id:
            return None
        return deepcopy(self.source_target) if self.source_target else None
