# Dark Reader: Firefox and FirefoxPWA

Configure each runtime independently using the [official Catppuccin instructions](https://github.com/catppuccin/dark-reader). Export existing settings before changing them. Use Dynamic mode, Catppuccin Mocha background `#1e1e2e`, text `#cdd6f4` and Custom selection `#585b70`. Preserve existing site preferences.

## Microsoft Teams

Keep Teams in its native light appearance with Dark Reader enabled. The local [Teams dynamic fix](teams-dynamic-fix.txt) is not an official Catppuccin port. It records the CSS iteratively tested by the owner in December 2026, reconstructed from the accepted snippets rather than exported from the live extension.

1. In the Teams PWA, open Dark Reader > More > All Settings > Advanced > Dev Tools > Per Site Editor.
2. Search for `teams.microsoft.com`. Back up any existing entry. If an upstream entry now exists, preserve its directives and review compatibility before combining CSS; do not blindly replace it.
3. For an empty entry, paste the contents of teams-dynamic-fix.txt (domain and CSS header included), save and reload Teams.
4. Verify neutral team names, Peach hover and active navigation icons, readable placeholders, and unchanged notification badges, logos, presence and document colours. Check authentication, chats, channels, calendar and calls.

The fix overrides observed Dark Reader-generated Fluent UI foreground variables and uses the observed team-name and navigation attributes. The SVG rule applies only to pressed launch tiles; it can affect multicolour SVGs in those tiles. The placeholder rule applies to native input placeholders throughout Teams. Future Teams or Dark Reader releases may change selectors or generated variables. This is a Mocha-specific fix, not a four-flavour theme.

## Rollback and ownership

Remove only the added Teams CSS in the Per Site Editor, or restore the previous entry from backup, save and reload. Restore exported settings if needed. Do not reset all site fixes or delete profiles. Keep Dark Reader enabled elsewhere and use per-site exceptions where document or scientific rendering requires it.

The asset is a repository reference for manual copying, not a deployed extension database or automatic policy. Repeat on each host/profile as needed. Regular Firefox and FirefoxPWA do not share settings.

Upstream: [Dark Reader](https://github.com/darkreader/darkreader), [developer tools](https://darkreader.org/help/en/#dev-tools).
