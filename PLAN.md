# PLAN.md — tmux, Catppuccin and BMRC shell aliases

## Goal and scope

Base: `kubuntu` at `c304894770fa4d187a53d8112819d6c9a1340f74`. Feature branch: `feat/tmux-catppuccin-all-hosts`.
The owner approved proceeding with implementation after repository investigation.
Replace the inherited FirefoxPWA plan on this feature branch only. Do not merge,
activate a live host, change native startup files, or update dependency pins.

## Findings and decisions

- Three desktop hosts import `home/common.nix` and its terminal bundle;
  BMRC uses a separate CLI-only profile.
- Home Manager at b477e688fdb29844e805cc87dd2417875fbdb853 exposes
  programs.tmux, its XDG config, plugins and extraConfig. Nixpkgs at
  0239e8531fa85b5e6c75eb4bac462c20a9aae230 packages Catppuccin tmux v2.1.3.
- BMRC's native tmux 2.7 is authoritative. Keep its palette-based theme,
  native server, dedicated socket, supervised pane entry, temporary config
  materialization and shared-lock boundary. Do not install the plugin or
  Nix tmux there. Its config symlink cannot be read directly by native tmux.
- Follow [Ham Vocke's guide](https://hamvocke.com/blog/a-guide-to-customizing-your-tmux-conf/)
  for Ctrl+A, literal prefix, | and - splits, Alt-arrow pane switching,
  reload, mouse and suppression of automatic renaming. Retain 10,000 lines
  of history. Desktop reload uses the generated XDG config; BMRC reload
  re-materializes the config outside the runtime via the native wrapper.
- Adapt shell aliases in managed BMRC Bash/Zsh, including eza navigation and
  available native equivalents of desktop aliases. Do not grow the HPC
  closure for optional utilities. Skip hardware, network benchmarking and
  service-management aliases; guard optional commands by availability.
  Preserve rsync-mirror's existing explicit --delete semantics; document it.

## Implementation

1. Add a shared tmux bindings file compatible with native tmux 2.7.
   Import it in a desktop Home Manager tmux module and BMRC's generated config.
2. Use the pinned Catppuccin plugin on desktops, set flavour from the shared
   theme option, and configure a simple status line. Preserve native palette
   colours on BMRC. No new flake inputs or runtime plugin downloads.
3. Extend tmux-hpc with a reload-config action and bind Ctrl+A r to it via
   a native asynchronous run-shell command. Keep wrapper checks and locks,
   no server in the Nix namespace, no user dotfile overwrite.
4. Factor desktop command aliases into a shared specification. Generate
   guarded native equivalents and eza aliases in the BMRC interactive
   fragments without enabling Home Manager's shell startup-file management.
5. Extend existing static tests and add generated-config smoke checks.
   Update README and BMRC runbook, including keybindings and alias limitations.
6. Review the feature branch diff; run scripts/check and the existing CI
   closure gate (2 GiB). Record any unexecuted checks. Verify live on the
   three desktop hosts and on BMRC native tmux 2.7 separately.

## Acceptance

- All three desktop Home Manager configurations install tmux and load the
  pinned Catppuccin plugin with the selected flavour.
- All four managed configurations implement the same keybindings and history
  policy. Reload works without killing existing sessions.
- BMRC keeps native tmux, ordinary native dotfiles and socket untouched;
  managed panes still hold shared locks and use the approved runtime.
- Aliases work in managed interactive Bash and explicitly sourced Zsh
  without modifying native shell startup files or adding HPC packages.
- Existing tests, all host builds, formatting and HPC closure-size gate pass.
  Catppuccin v2.1.3 preserves already-set theme colour options; switching
  desktop flavour requires a fresh server after existing sessions finish.
  Live terminal key interception, native tmux 2.7 reload and cluster
  interoperability require operator verification; CI is not live acceptance.
