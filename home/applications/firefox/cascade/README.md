# Cascade for Firefox

Source: https://github.com/cascadefox/cascade/tree/52dd00e76348bab226701c6316a8b6581549d21b (MIT; see LICENSE). UPSTREAM-SHA1SUMS records upstream Git blob IDs. The five layout includes are concatenated in Home Manager; the original mouse configuration is retained as reference. The local userChrome.css supplies layout variables and Peach focus/active tab accents, omitting upstream colour overrides and rules hiding navigation, window controls, menus and permission indicators. Firefox Color remains the palette authority. Upstream tab layout hides new-tab buttons; the local stylesheet restores their native display. No upstream installer is executed.

## Activation

In regular Firefox open about:profiles and identify the existing profile root under ~/.mozilla/firefox. Back up any existing chrome directory outside Git, and close Firefox. Set desktop.firefox.profilePath to the relative directory name in your existing host/user configuration only after confirming the path. This option defaults to null; no profile is selected automatically. Home Manager manages only the two CSS files, not profiles.ini or user.js. Existing unmanaged files may cause activation to refuse a collision; move them to a safe backup only with owner approval. Do not force overwrite. Restart Firefox after the normal repository apply. Keep Firefox Color Mocha Peach active.

Check horizontal tabs, narrow/wide windows, menus, window controls, back/forward, new/close tabs, permission/security indicators, extension access, Bitwarden, Zotero and Tridactyl. Firefox internal CSS is version-sensitive; upstream README warns of maintenance limitations. Live compatibility is not established by CI. FirefoxPWA is unaffected.

## Rollback

Unset profilePath or revert the Home Manager generation, then restore backed-up CSS files if needed. Restart Firefox. Do not remove the profile or extension settings.
