# Cascade for Firefox

Source: https://github.com/cascadefox/cascade/tree/52dd00e76348bab226701c6316a8b6581549d21b (MIT; see LICENSE). UPSTREAM-SHA1SUMS records upstream Git blob IDs. The five layout includes are concatenated in Home Manager; the original mouse configuration is retained as reference. The local userChrome.css supplies layout variables and Peach focus/active tab accents, omitting upstream colour overrides and rules hiding navigation, window controls, menus and permission indicators. Firefox Color remains the palette authority. Upstream tab layout hides new-tab buttons; the local stylesheet restores their native display. No upstream installer is executed.

## Activation

Automatic discovery runs at Home Manager activation, after managed CSS assets are linked in the XDG config directory. It reads profiles.ini and installs.ini without changing them. A unique installation default takes priority, followed by a unique profile default or sole eligible profile. Conflicting installation defaults, missing profiles and unmanaged CSS cause a reported skip. Only existing relative, direct-child regular Firefox profiles are eligible; absolute paths and symlinked profiles are intentionally excluded. An explicit desktop.firefox.profilePath selects a registered eligible profile instead.

The installer links only userChrome.css and userContent.css to the managed XDG assets. It never overwrites existing files or foreign symlinks. Back up existing chrome CSS outside Git before manually resolving a conflict. Close Firefox before apply and restart afterward. No profile registration or user.js is generated.

Check horizontal tabs, narrow/wide windows, menus, window controls, back/forward, new/close tabs, permission/security indicators, extension access, Bitwarden, Zotero and Tridactyl. Firefox internal CSS is version-sensitive; upstream README warns of maintenance limitations. Live compatibility is not established by CI. FirefoxPWA is unaffected.

## Rollback

Set desktop.firefox.cascade.enable = false and apply to remove the two owned links from the selected profile. If the default profile changed, select the previous profile explicitly for cleanup. Before reverting to a generation without the installer, disable Cascade and apply first; otherwise dangling links may remain. Restore backed-up CSS if needed. Restart Firefox. Do not remove the profile or extension settings.
