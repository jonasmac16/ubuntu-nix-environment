# Cascade for Firefox

Source: https://github.com/cascadefox/cascade/tree/52dd00e76348bab226701c6316a8b6581549d21b (MIT; see LICENSE). UPSTREAM-SHA1SUMS records upstream Git blob IDs. The five layout includes are concatenated in Home Manager. Both upstream configuration variants are retained as references. The local userChrome.css is based on the pinned keyboard-driven cascade-config.css, with security/permission and extension identity indicators retained, toolbar darkening disabled to preserve Firefox Color, and no supplemental palette overrides. Back/forward and window controls, tab close buttons and all-tabs button are hidden; the hamburger menu is minimised. The extension menu is not hidden. Upstream colour overrides are excluded. Firefox Color selection is user-managed and independent of desktop flavour; unsupported internal surfaces use native Firefox colours. userContent.css is comment-only. No upstream installer is executed.

## Activation

Automatic discovery runs at Home Manager activation, after managed CSS assets are linked in the XDG config directory. It reads profiles.ini and installs.ini without changing them. A unique installation default takes priority, followed by a unique profile default or sole eligible profile. Conflicting installation defaults, missing profiles and unmanaged CSS cause a reported skip. Only existing relative, direct-child regular Firefox profiles are eligible; absolute paths and symlinked profiles are intentionally excluded. An explicit desktop.firefox.profilePath selects a registered eligible profile instead.

The installer links only userChrome.css and userContent.css to the managed XDG assets. It never overwrites existing files or foreign symlinks. Back up existing chrome CSS outside Git before manually resolving a conflict. Close Firefox before apply and restart afterward. No profile registration or user.js is generated.

Check horizontal tabs, narrow/wide windows, keyboard access to menus, window controls, back/forward and new/close tabs, visible permission/security indicators, extension access, Bitwarden, Zotero and Tridactyl. Firefox internal CSS is version-sensitive; upstream README warns of maintenance limitations. Live compatibility is not established by CI. Check native URL-bar focus and internal-page readability on Firefox 161.0 (owner-reported version). FirefoxPWA is unaffected.

## Rollback

Set desktop.firefox.cascade.enable = false and apply to remove the two owned links from the selected profile. If the default profile changed, select the previous profile explicitly for cleanup. Before reverting to a generation without the installer, disable Cascade and apply first; otherwise dangling links may remain. Restore backed-up CSS if needed. Restart Firefox. Do not remove the profile or extension settings.
