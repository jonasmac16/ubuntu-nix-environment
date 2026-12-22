#!/usr/bin/env python3
"""Paste Klipper and Emojier selections into the previously focused window."""

import asyncio
import configparser
from contextlib import suppress
import gettext
import json
import os
from pathlib import Path
import signal
import sys

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.events import GLibEventLoop
from gi.repository import GLib, GLibUnix

from support.emoji_window_closer import EmojiWindowCloser
from support.focus_guard import FocusGuard
from support.keyboard_portal import KeyboardPortal
from support.kwin_scripts import KWinScripts


FOCUS_SETTLE_SECONDS = 0.100
TARGET_RETURN_TIMEOUT_SECONDS = 5
KEY_INTERVAL_SECONDS = 0.030
# XKB keysyms: Shift_L and Insert. Keep modifier changes separate.
PASTE_KEY_EVENTS = ((0xFFE1, True), (0xFF63, True),
                    (0xFF63, False), (0xFFE1, False))


def resolve_future(future):
    """Complete a signal's awaitable result, ignoring duplicate notifications."""
    if not future.done():
        future.set_result(None)


def translated_klipper_caption():
    """Look up the popup title using Plasma's configured UI language."""
    config = configparser.ConfigParser(interpolation=None)
    config.read(Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
                / "plasma-localerc")
    language = config.get("Translations", "LANGUAGE", fallback="")
    translation = gettext.translation("klipper", "/usr/share/locale",
                                      languages=language.split(":") if language else None,
                                      fallback=True)
    return translation.gettext("Clipboard Popup")


class AutoPaste(dbus.service.Object):
    """Connect clipboard selections and KWin focus notifications to a paste task."""

    def __init__(self, bus, name):
        super().__init__(name, "/ca/vasilevsky/AutoPaste")
        self.klipper_popup_caption = translated_klipper_caption()
        self.active_window = None
        self.focus_changed = asyncio.Event()
        self.focus_guard = FocusGuard()
        self.paste_task = None
        self.shutdown_result = asyncio.get_running_loop().create_future()
        self.keyboard_portal = KeyboardPortal(bus, self.report_failure)
        self.kwin_scripts = KWinScripts(bus)
        self.emoji_closer = EmojiWindowCloser(name, self.kwin_scripts)
        bus.add_signal_receiver(
            self.on_clipboard_history_updated, signal_name="clipboardHistoryUpdated",
            dbus_interface="org.kde.klipper.klipper", bus_name="org.kde.klipper", path="/klipper")

    @dbus.service.method("ca.vasilevsky.AutoPaste", in_signature="s", out_signature="")
    def FocusChanged(self, properties):
        """Receive a window snapshot and preserve the window that opened the picker."""
        window = json.loads(str(properties))
        self.focus_guard.observe(window, self.is_clipboard_source)
        self.active_window = window
        self.focus_changed.set()

    def on_clipboard_history_updated(self):
        """Treat a clipboard update while a source has focus as a selection."""
        source_window = self.active_window
        if (self.shutdown_result.done() or self.paste_task is not None
                or not self.is_clipboard_source(source_window)):
            return

        target_window = self.focus_guard.target_for(source_window)
        if not target_window or not target_window.get("internalId"):
            # Never guess a destination when focus provenance is missing.
            print("Auto-paste cancelled: no safe pre-picker target was recorded.", flush=True)
            return

        self.paste_task = asyncio.create_task(
            self.paste_selection(source_window, target_window))
        self.paste_task.add_done_callback(self.on_paste_finished)

    def on_paste_finished(self, task):
        """Allow the next selection, or propagate an unexpected failure to run()."""
        self.paste_task = None
        if not task.cancelled():
            error = task.exception()
            if error is not None:
                self.report_failure(error)

    async def paste_selection(self, source_window, target_window):
        """Paste only into the exact window that was active before the picker opened."""
        target_id = target_window["internalId"]
        try:
            if source_window["resourceClass"] == "org.kde.plasma.emojier":
                await self.emoji_closer.close(source_window["internalId"])

            if not await self.wait_for_original_target(target_id):
                return

            # Approval may display a permission dialog and steal focus. The target
            # identity remains fixed; a different non-picker window is never substituted.
            await self.keyboard_portal.get_approval()

            if not await self.wait_for_original_target(target_id, settle=True):
                return

            await self.send_paste_keys(target_id)
        finally:
            # Focus changes, cancellation, or errors can interrupt a held modifier.
            self.keyboard_portal.release_held_keys()

    async def wait_for_original_target(self, target_id, settle=False):
        """Wait briefly for the recorded window; fail closed if it does not return."""
        try:
            await asyncio.wait_for(
                self.wait_for_focus(lambda window: self.is_window(window, target_id)),
                TARGET_RETURN_TIMEOUT_SECONDS)
            if settle:
                await asyncio.wait_for(
                    self.wait_for_target_to_settle(target_id),
                    TARGET_RETURN_TIMEOUT_SECONDS)
            return self.is_window(self.active_window, target_id)
        except asyncio.TimeoutError:
            print("Auto-paste cancelled: original target did not regain stable focus.", flush=True)
            return False

    async def wait_for_target_to_settle(self, target_id):
        """Wait until the original destination stays focused for the settling delay."""
        while True:
            await self.wait_for_focus(lambda window: self.is_window(window, target_id))
            self.focus_changed.clear()
            try:
                await asyncio.wait_for(self.focus_changed.wait(), FOCUS_SETTLE_SECONDS)
            except asyncio.TimeoutError:
                if self.is_window(self.active_window, target_id):
                    return

    async def send_paste_keys(self, target_id):
        """Send Shift+Insert, stopping if focus leaves the recorded destination."""
        for keysym, pressed in PASTE_KEY_EVENTS:
            if not self.is_window(self.active_window, target_id):
                return
            self.keyboard_portal.send_key(keysym, pressed)
            await asyncio.sleep(KEY_INTERVAL_SECONDS)

    def is_clipboard_source(self, window):
        """Recognize Emojier by class and Klipper by class plus translated caption."""
        return bool(window and (
            window["resourceClass"] == "org.kde.plasma.emojier" or
            (window["resourceClass"] == "org.kde.plasmashell" and
             window["caption"] == self.klipper_popup_caption)))

    @staticmethod
    def is_window(window, window_id):
        """Compare KWin's window identity, allowing for no active window."""
        return bool(window and window.get("internalId") == window_id)

    async def wait_for_focus(self, predicate):
        """Return the current window once it satisfies the caller's condition."""
        while not predicate(self.active_window):
            self.focus_changed.clear()
            await self.focus_changed.wait()
        return self.active_window

    def report_failure(self, error):
        """Make a callback failure terminate the awaited application coroutine."""
        if not self.shutdown_result.done():
            self.shutdown_result.set_exception(error)


async def run():
    """Watch selections until a stop signal or a callback failure arrives."""
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    name = dbus.service.BusName("ca.vasilevsky.AutoPaste", bus, do_not_queue=True)
    app = AutoPaste(bus, name)

    def on_stop_signal():
        resolve_future(app.shutdown_result)
        return False

    for signum in (signal.SIGINT, signal.SIGTERM):
        GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signum, on_stop_signal)
    try:
        with app.kwin_scripts.running("focus.js", "klipper-auto-paste", app.report_failure):
            print(f"Watching Klipper ({app.klipper_popup_caption!r}) and Emojier. Ctrl+C stops.", flush=True)
            await app.shutdown_result
    finally:
        if app.paste_task is not None:
            paste_task = app.paste_task
            paste_task.cancel()
            with suppress(asyncio.CancelledError):
                await paste_task


def main():
    """Run asyncio coroutines and GLib callbacks on the same event loop."""
    loop = GLibEventLoop(GLib.MainContext.default())
    try:
        with loop:
            return loop.run_until_complete(run())
    finally:
        loop.close()


if __name__ == "__main__":
    sys.exit(main())
