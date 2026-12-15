# Catppuccin Stylus styles

The `import.json` file is the original Stylus export supplied with this configuration. It is not regenerated or rewritten. It contains 136 enabled Catppuccin UserCSS styles, each configured for Latte in light mode, Mocha in dark mode and Peach as its accent.

Home Manager exposes the same source file at:

**`~/.config/stylus/import.json`**

Stylus is installed declaratively in regular Firefox and in the separate FirefoxPWA Firefox runtime. The styles themselves are imported manually into each browser's own Stylus storage.

## First-run import

Import the file separately in every browser profile in which you want these styles. Regular Firefox and FirefoxPWA do not share extension storage, so importing it in one does not populate the other.

Before importing, use **Stylus Manager > Manage > Export** in that browser to save a backup of any existing installed styles. The import changes Stylus-owned extension storage and is not automatically reversible through Home Manager. Keep backups outside the repository and do not commit them.

For each browser:

1. Open the browser (regular Firefox, or a FirefoxPWA application).
2. In regular Firefox, open the Stylus extension manager. In FirefoxPWA, open one of the PWA windows and press **F6**, **Ctrl+L** or **Alt+D** to open its URL input; enter **`about:addons`** and press Enter.
3. In the FirefoxPWA add-ons manager, find Stylus and open its **Manage** page. Then select **Import** (the import/export control in the manager toolbar).
4. Choose **`~/.config/stylus/import.json`**.
5. Review the imported styles and confirm that the expected styles are enabled.
6. Leave the supplied automatic style-update settings intact unless you intend to manage updates manually.

If an import duplicates a style or changes a customised style, stop and restore only the affected styles from the backup made before importing.

## Storage and ownership

Stylus owns its browser storage, extension UUID mappings and installed-style database. Regular Firefox and FirefoxPWA maintain independent profiles and independent Stylus data. This repository only deploys the JSON export; it does not copy, synchronise or overwrite extension-owned storage.

The export's `patchCsp` setting is enabled. Stylus documents this as a feature for styles that need to adjust a site's Content Security Policy. It can change how page CSP restrictions affect styles; only import trusted styles and keep the enabled-style list under review.

The export is not rewritten to force regenerated flavour variants: its original source and metadata are preserved. Each imported UserCSS entry already records the Latte/Mocha/Peach selection.

Upstream: [Stylus](https://github.com/openstyles/stylus), [PWAsForFirefox app-browser FAQ](https://pwasforfirefox.filips.si/help/faq/), [Catppuccin Userstyles](https://github.com/catppuccin/userstyles), [Catppuccin userstyles customizer](https://catppuccin-userstyles-customizer.uncenter.dev/).
