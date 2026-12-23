"""Obtain keyboard permission and send keys through the desktop portal."""

import asyncio
import os
from pathlib import Path
import tempfile
import uuid

import dbus


KEYBOARD_DEVICE = 1
PERSIST_UNTIL_REVOKED = 2


class KeyboardPortal:
    def __init__(self, bus, report_failure):
        self.bus = bus
        self.report_failure = report_failure
        self.remote_desktop_portal = dbus.Interface(
            bus.get_object("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop"),
            "org.freedesktop.portal.RemoteDesktop")
        self.approved_session = None
        self.held_keys = set()

    async def get_approval(self):
        """Obtain keyboard access, reusing the current session or saved approval."""
        if self.approved_session is not None:
            return
        print("Requesting keyboard access (or restoring saved approval)...", flush=True)
        session = await self._create_session()
        self._watch_session_closed(session)
        await self._select_keyboard(session)
        approval = await self._start_session(session)
        self._save_approval(approval)
        self.approved_session = session
        print("Keyboard access granted; waiting for the target window.", flush=True)

    async def _create_session(self):
        random_token = "paste_" + uuid.uuid4().hex
        result = await self._request_and_wait_for_response(
            "CreateSession", (), {"session_handle_token": random_token})
        return dbus.ObjectPath(result["session_handle"])

    def _watch_session_closed(self, session):
        self.bus.add_signal_receiver(
            lambda *args: self.report_failure(RuntimeError("portal session closed")),
            signal_name="Closed", dbus_interface="org.freedesktop.portal.Session", path=session)

    async def _select_keyboard(self, session):
        options = {"types": dbus.UInt32(KEYBOARD_DEVICE),
                   "persist_mode": dbus.UInt32(PERSIST_UNTIL_REVOKED)}
        token = read_approval_token()
        if token:
            options["restore_token"] = token
        await self._request_and_wait_for_response("SelectDevices", (session,), options)

    async def _start_session(self, session):
        approval = await self._request_and_wait_for_response("Start", (session, ""), {})
        if not int(approval.get("devices", 0)) & KEYBOARD_DEVICE:
            raise RuntimeError("keyboard access was not granted")
        return approval

    def _save_approval(self, approval):
        save_approval_token(approval_token_path(), approval.get("restore_token"))

    def send_key(self, keysym, pressed):
        self.remote_desktop_portal.NotifyKeyboardKeysym(
            self.approved_session, dbus.Dictionary({}, signature="sv"),
            dbus.Int32(keysym), dbus.UInt32(int(pressed)))
        if pressed:
            self.held_keys.add(keysym)
        else:
            self.held_keys.discard(keysym)

    def release_held_keys(self):
        for keysym in list(self.held_keys):
            try:
                self.send_key(keysym, False)
            except dbus.DBusException:
                pass

    async def _request_and_wait_for_response(self, method, arguments, options):
        request_token = "paste_" + uuid.uuid4().hex
        options = {**options, "handle_token": request_token}
        sender = self.bus.get_unique_name()[1:].replace(".", "_")
        request_path = f"/org/freedesktop/portal/desktop/request/{sender}/{request_token}"
        request_future = asyncio.get_running_loop().create_future()

        def failed(error):
            if not request_future.done():
                request_future.set_exception(error)

        def response(code, results):
            if request_future.done():
                return
            if code:
                failed(RuntimeError("permission request cancelled" if code == 1 else
                                    "permission request failed"))
            else:
                request_future.set_result(results)

        response_subscription = self.bus.add_signal_receiver(
            response, signal_name="Response",
            dbus_interface="org.freedesktop.portal.Request", path=request_path)
        try:
            getattr(self.remote_desktop_portal, method)(
                *arguments, dbus.Dictionary(options, signature="sv"),
                reply_handler=lambda handle: None, error_handler=failed)
            return await request_future
        finally:
            response_subscription.remove()


def read_approval_token():
    """Return saved approval, or an empty string on the first run."""
    try:
        return approval_token_path().read_text().strip()
    except FileNotFoundError:
        return ""


def approval_token_path():
    """Locate the cached token used to restore approval across program runs."""
    return (Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
            / "kde-auto-paste" / "restore_token")


def save_approval_token(path, token):
    """Replace the saved approval, or remove it if the portal did not issue one."""
    if not token:
        path.unlink(missing_ok=True)
        print("Portal did not save approval; it will ask again next run.", flush=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            file.write(str(token))
        temporary.replace(path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
