# Upstream provenance

This directory contains a pinned, vendored copy of
[vasi/kde-auto-paste](https://github.com/vasi/kde-auto-paste) at revision
`0bab93dfe231b79fb53ad913020de76e00473112`.

The upstream project is distributed under the BSD 2-Clause license; see
[LICENSE](LICENSE). The following upstream components are retained:

- `support/focus.js`
- `support/close_emojier.js`
- `support/emoji_window_closer.py`
- `support/kwin_scripts.py`
- `support/keyboard_portal.py`

`auto_paste.py` is adapted from that revision to require the exact window
that was active when the picker opened. A missing, changed, or unavailable
target causes cancellation rather than selecting another application.
`support/focus_guard.py` and its tests are new repository-owned code.

The helper is vendored rather than fetched at login. No installer is run and
no mutable upstream branch is referenced. Re-check the upstream revision,
license, and source provenance before changing this snapshot.
