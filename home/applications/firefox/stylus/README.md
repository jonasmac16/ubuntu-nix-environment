# Catppuccin Stylus styles

The import.json file is the original Stylus export supplied with the implementation plan. It is not regenerated or rewritten. It contains 136 enabled Catppuccin UserCSS styles, each configured for Latte in light mode, Mocha in dark mode and Peach as its accent.

Home Manager exposes the file at:

**~/.config/stylus/import.json**

## First-run import

Before importing, use Stylus Manager > Manage > Export to save a backup of any existing installed styles. The import is performed in Stylus-owned storage and is not automatically reversible through Home Manager. Keep the export outside the repository and do not commit it.

1. Open Firefox and open the Stylus extension manager.
2. Select **Manage** and then **Import** (the import/export control in the manager toolbar).
3. Choose **~/.config/stylus/import.json**.
4. Review the imported styles in the manager and confirm that the styles you use are enabled.
5. Leave the supplied automatic update settings intact unless you intend to manage updates manually.
6. Confirm the expected styles appear and are enabled. If the import duplicates an existing style or changes a customised style, stop and restore only the affected style from your pre-import export.

Stylus owns its browser storage, UUID mappings and installed-style database. This repository only deploys the export file; it does not copy into or overwrite extension-owned storage.

The export's patchCsp setting is enabled in the supplied file. Stylus documents this as a feature for styles that need to adjust a site's Content Security Policy. It can change how page CSP restrictions affect styles; only import trusted styles and keep the enabled-style list under review.

The export is not rewritten to force a regenerated flavour variant: its original source and metadata are preserved. Each imported UserCSS entry already records the owner's Mocha/Latte/Peach selection.

Upstream: [Stylus](https://github.com/openstyles/stylus), [Catppuccin Userstyles](https://github.com/catppuccin/userstyles), [Catppuccin userstyles customizer](https://catppuccin-userstyles-customizer.uncenter.dev/).
