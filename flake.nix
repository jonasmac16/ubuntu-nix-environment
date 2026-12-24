{
  description = "Kubuntu workstation configuration for Jonas";

  # Official Vicinae binary cache; published key from upstream documentation.
  nixConfig = {
    extra-substituters = [ "https://vicinae.cachix.org" ];
    extra-trusted-public-keys = [
      "vicinae.cachix.org-1:1kDrfienkGHPYbkpNj1mWTr7Fm1+zcenzgTizIcI3oc="
    ];
  };

  inputs = {
    nixpkgs.url = "git+https://github.com/NixOS/nixpkgs?ref=nixpkgs-unstable&shallow=1";
    nixGL = {
      url = "github:nix-community/nixGL/4306ae1d15adf3d386f1462b330d4f2648404711";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    home-manager = {
      url = "git+https://github.com/nix-community/home-manager?ref=master";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    plasma-manager = {
      url = "github:nix-community/plasma-manager/trunk";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.home-manager.follows = "home-manager";
    };
    spicetify-nix = {
      url = "github:Gerg-L/spicetify-nix/a14e0837b28bfcb8ba2fffde0f8d74a114a54cc9";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    desktop-auto-back-and-forth = {
      url = "github:Sporif/desktop-auto-back-and-forth/57a32e26c0389f5f1331a5f5435b7bc143d5b8dc";
      flake = false;
    };
    kwin-scripts = {
      url = "git+https://gitlab.com/carmanaught/kwin-scripts.git?rev=eb3dd9bcc0276d6a36bab8fb49fc2e061f9ac874";
      flake = false;
    };
    nokara-source = {
      # Pinned by revision so the lock keeps the exact upstream source even
      # though the default branch moves. Nokara is a pure-data Plasma applet
      # (QML/JavaScript only, no native library), so it is installed as
      # pinned user data through Home Manager (see home/desktop/extensions.nix).
      url = "github:n3thshan/nokara/bf0d003b856bfdb8b43d6767488e794bfbb03c2d";
      flake = false;
    };
    window-title = {
      url = "github:harunkrl/plasma6-window-title-applet";
      flake = false;
    };
    # Keep Vicinae's own Nixpkgs pin independent from this repository's pin.
    vicinae.url = "github:vicinaehq/vicinae/ed0e22a9e3466d5fb8020d53b408cbe2ec183184";
    vicinae-extensions = {
      url = "github:vicinaehq/extensions/c27cc657ec6a16f24c8b202bfbd3d9c600fdf632";
      inputs.vicinae.follows = "vicinae";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      nixGL,
      home-manager,
      plasma-manager,
      spicetify-nix,
      nokara-source,
      kwin-scripts,
      desktop-auto-back-and-forth,
      window-title,
      vicinae,
      vicinae-extensions,
    }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
        config.allowUnfree = true;
        # Explicitly approved for Zotero 10.0.4's bundled engine. Remove this
        # exact exception once Zotero moves to a supported ESR; never wildcard it.
        config.permittedInsecurePackages = [ "firefox-esr-140-bin-unwrapped-140.17.0esr" ];
        overlays = [
          # Kubuntu owns the Plasma/KWin/Qt runtime and the KDE applications.
          # Panel Colorizer is the single deliberate Nix-managed native
          # exception because no Kubuntu package exists for it, by the
          # repository owner's explicit decision:
          #
          #  - Panel Colorizer ships a native Qt plugin compiled against the
          #    pinned Nix Qt/KF6/Plasma. Distro Plasma loads it as a
          #    documented, deliberate exception: plasma-manager's panel
          #    module installs the widget package into home.packages
          #    automatically, and home/desktop/startup.nix wires the QML import path
          #    through Plasma's own plasma-workspace/env mechanism. Live
          #    loading on the target Plasma 6.6 host remains a mandatory
          #    verification step, recorded in docs/kubuntu-migration.md.
          #
          #  - plasmusic-toolbar is pure data and its automatic profile
          #    install stays neutralized: it is linked as user data in
          #    home/desktop/extensions.nix instead, so no duplicate copy lands in the
          #    profile's share directory.
          (_: prev: {
            plasmusic-toolbar = prev.runCommand "plasma-manager-widget-neutralized" { } "mkdir -p $out";
            # The data-only plasmoid files for the user data link in
            # home/desktop/extensions.nix. The nixpkgs package is a stdenvNoCC copy of
            # the pinned upstream v4.3.1 source with no runtime
            # dependencies; only its data files are consumed.
            plasmusic-toolbar-data = prev.plasmusic-toolbar;
          })
        ];
      };
      # Patch the pinned official Bitwarden extension at build time. Its copies
      # are sent through wl-copy --sensitive so KDE receives the password MIME
      # marker. Keep the upstream source revision and npm dependency lock.
      vicinaeExtensions = vicinae-extensions.packages.${system} // {
        bitwarden = vicinae-extensions.packages.${system}.bitwarden.overrideAttrs (old: {
          postPatch = (old.postPatch or "") + ''
            patch -p1 < ${./patches/vicinae-bitwarden-sensitive-clipboard.patch}
          '';
        });
      };
      hosts = [
        "workstation-orcrb"
        "laptop-xps"
        "laptop-xps-2in1"
      ];
      hpcFor =
        extraModules:
        home-manager.lib.homeManagerConfiguration {
          pkgs = import nixpkgs { inherit system; };
          modules = [ ./home/hosts/bmrc-hpc.nix ] ++ extraModules;
        };
      homeFor =
        hostname: extraModules:
        home-manager.lib.homeManagerConfiguration {
          inherit pkgs;
          extraSpecialArgs = {
            inherit hostname;
            nixGLPackages = nixGL.packages;
            spicePkgs = spicetify-nix.legacyPackages.${system};
            windowTitleSource = window-title;
            kwinScriptsSource = kwin-scripts;
            desktopAutoBackAndForthSource = desktop-auto-back-and-forth;
            nokaraSource = nokara-source;
            vicinaePackage = vicinae.packages.${system}.default;
            vicinaeExtensions = vicinaeExtensions;
          };
          modules = [
            vicinae.homeManagerModules.default
            plasma-manager.homeModules.plasma-manager
            spicetify-nix.homeManagerModules.default
            ./home/common.nix
            ./home/hosts/${hostname}.nix
          ]
          ++ extraModules;
        };
    in
    {
      lib.mkHpcHome =
        identity:
        hpcFor [
          {
            home.username = identity.username;
            home.homeDirectory = identity.homeDirectory;
          }
        ];

      homeConfigurations =
        builtins.listToAttrs (
          map (hostname: {
            name = hostname;
            value = homeFor hostname [ ];
          }) hosts
        )
        // {
          bmrc-hpc = hpcFor [ ];
        };

      packages.${system}.home-manager = home-manager.packages.${system}.home-manager;
      formatter.${system} = pkgs.nixfmt-tree;
      # Build every host's selected configuration without asserting specific
      # desktop preferences, applications, widgets or shortcut assignments.
      checks.${system} = builtins.listToAttrs (
        map (hostname: {
          name = hostname;
          value = self.homeConfigurations.${hostname}.activationPackage;
        }) (hosts ++ [ "bmrc-hpc" ])
        ++ map (host: {
          name = "storage-${host}";
          value =
            let
              cfg = self.homeConfigurations.${host}.config;
              fixture = builtins.fromJSON (builtins.readFile ./storage/fixtures/locations.json);
              alternate = (homeFor host [ { unifiedStorage.manifest = fixture; } ]).config;
              enabled = host == "laptop-xps-2in1";
              exclusionFile = cfg.xdg.dataFile."unified-storage/backup-exclusions.json";
              exclusions = builtins.fromJSON exclusionFile.text;
              expectedSettings = nixpkgs.lib.optionalAttrs enabled {
                sync_dir = "/home/jonas/Storage/OneDrive";
                resync = "false";
                resync_auth = "false";
              };
            in
            assert builtins.any (p: nixpkgs.lib.getName p == "storage") cfg.home.packages;
            assert cfg.programs.onedrive.enable;
            assert cfg.programs.onedrive.settings == { };
            assert !(cfg.xdg.configFile ? "onedrive/config");
            assert !(cfg.home.activation ? checkStorageOneDriveMigration);
            assert builtins.elem "Storage/Backup" exclusions.paths;
            assert builtins.length exclusions.paths == 7;
            assert (alternate.xdg.configFile ? "onedrive/config") == enabled;
            assert (alternate.home.activation ? checkStorageOneDriveMigration) == enabled;
            assert alternate.programs.onedrive.settings == expectedSettings;
            pkgs.runCommand "storage-${host}-evaluation" { } "touch $out";
        }) hosts
        ++ [
          {
            name = "storage-hpc-exclusion";
            value =
              let
                cfg = self.homeConfigurations.bmrc-hpc.config;
              in
              assert !(builtins.any (p: nixpkgs.lib.getName p == "storage") cfg.home.packages);
              assert !(cfg.xdg.dataFile ? "unified-storage/backup-exclusions.json");
              assert !(cfg.home.activation ? checkStorageOneDriveMigration);
              pkgs.runCommand "storage-hpc-exclusion" { } "touch $out";
          }
        ]
        ++ builtins.concatLists (
          map (
            hostname:
            map (flavor: {
              name = "theme-${hostname}-${flavor}";
              value =
                let
                  alternate = (if hostname == "bmrc-hpc" then hpcFor else homeFor hostname) [
                    { desktop.theme.catppuccin.flavor = nixpkgs.lib.mkForce flavor; }
                  ];
                  generation = builtins.unsafeDiscardStringContext alternate.activationPackage.drvPath;
                in
                assert
                  hostname == "bmrc-hpc"
                  || builtins.hasAttr "catppuccin-${flavor}" alternate.config.programs.vicinae.themes;
                assert
                  hostname == "bmrc-hpc"
                  || alternate.config.programs.vicinae.settings.theme.light.name == "catppuccin-${flavor}";
                assert
                  hostname == "bmrc-hpc"
                  || alternate.config.programs.vicinae.settings.theme.dark.name == "catppuccin-${flavor}";
                pkgs.runCommand "theme-${hostname}-${flavor}-evaluation" { inherit generation; } ''
                  printf '%s\n' "$generation" > "$out"
                '';
            }) (builtins.attrNames (import ./home/desktop/catppuccin-palette.nix))
          ) (hosts ++ [ "bmrc-hpc" ])
        )
        ++ map (host: {
          name = "tmux-${host}";
          value =
            let
              cfg = self.homeConfigurations.${host}.config;
              hpc = host == "bmrc-hpc";
              conf = cfg.xdg.configFile.${if hpc then "bmrc-hpc/tmux.conf" else "tmux/tmux.conf"}.source;
              palette = (import ./home/desktop/catppuccin-palette.nix).${cfg.desktop.theme.catppuccin.flavor};
            in
            assert cfg.programs.tmux.enable == !hpc;
            assert !hpc || !(builtins.any (p: (p.pname or "") == "tmux") cfg.home.packages);
            # BMRC stays on native tmux 2.7 and must never load the
            # Catppuccin plugin (which requires a newer tmux runtime).
            assert !hpc || !(nixpkgs.lib.hasInfix "catppuccin" (builtins.readFile conf));
            pkgs.runCommand "tmux-${host}-config" { nativeBuildInputs = [ pkgs.tmux ]; } ''
              export HOME="$TMPDIR/home" TMUX_TMPDIR="$TMPDIR" TERM=screen-256color
              mkdir -p "$HOME"
              trap 'tmux -L config-test kill-server 2>/dev/null || true' EXIT
              tmux -L config-test -f "${conf}" new-session -d -s config-test "sleep 60"
              test "$(tmux -L config-test show-options -gv prefix)" = C-a
              test "$(tmux -L config-test show-options -gv mouse)" = on
              test "$(tmux -L config-test show-options -gv history-limit)" = 10000
              test "$(tmux -L config-test show-options -gwv automatic-rename)" = off
              tmux -L config-test list-keys -T prefix | grep -F 'split-window -h'
              tmux -L config-test list-keys -T prefix | grep -F 'split-window -v'
              tmux -L config-test list-keys -T root | grep -F 'M-Left' | grep -F 'select-pane -L'
              ${nixpkgs.lib.optionalString (!hpc) ''
                test "$(tmux -L config-test show-options -gv @catppuccin_flavor)" = "${cfg.desktop.theme.catppuccin.flavor}"
                # Catppuccin is sourced synchronously from its pinned Nix
                # package during config parsing; its palette must be present.
                for attempt in {1..50}; do
                  thm_bg="$(tmux -L config-test show-options -gqv @thm_bg 2>/dev/null || true)"
                  [[ "$thm_bg" == "${palette.base}" ]] && break
                  sleep 0.1
                done
                test "$thm_bg" = "${palette.base}"
              ''}
              touch "$out"
            '';
        }) (hosts ++ [ "bmrc-hpc" ])
        ++ [
          {
            name = "bmrc-hpc-aliases";
            value =
              let
                cfg = self.homeConfigurations.bmrc-hpc.config;
                aliases = cfg.xdg.configFile."bmrc-hpc/aliases".source;
              in
              pkgs.runCommand "bmrc-hpc-aliases"
                {
                  nativeBuildInputs = [
                    pkgs.bash
                    pkgs.zsh
                    pkgs.gnugrep
                  ];
                }
                ''
                  for shell in bash zsh; do
                    "$shell" -n "${aliases}"
                    "$shell" -c 'set -e; source "$1"; alias l; alias ll; alias tree; alias egrep; alias fgrep' "$shell" "${aliases}" > "$TMPDIR/aliases"
                    grep -F 'eza' "$TMPDIR/aliases"
                    grep -F 'grep -E --color=auto' "$TMPDIR/aliases"
                    grep -F 'grep -F --color=auto' "$TMPDIR/aliases"
                  done
                  touch "$out"
                '';
          }
        ]
        ++ map (host: {
          name = "navigation-${host}";
          value =
            let
              plasma = self.homeConfigurations.${host}.config.programs.plasma;
              count = if host == "laptop-xps-2in1" then 4 else 10;
              keys = plasma.shortcuts.kwin;
            in
            assert builtins.length plasma.kwin.virtualDesktops.names == count;
            assert builtins.all (n: keys."Switch to Desktop ${toString n}" == [ ]) (nixpkgs.lib.range 1 10);
            assert builtins.all (
              n:
              keys."Switch to Desktop ${toString n} (AutoBackAndForth)"
              == (if n > count then [ ] else "Meta+${if n == 10 then "0" else toString n}")
            ) (nixpkgs.lib.range 1 10);
            assert keys."Toggle Last Used Desktop" == "Meta+Z";
            assert plasma.krunner.position == "center";
            assert
              plasma.shortcuts."org.kde.krunner.desktop"._launch == [
                "Meta+D"
                "Alt+F2"
              ];
            assert plasma.hotkeys.commands.launch-search.command == "/usr/bin/krunner --runner baloosearch";
            assert !(plasma.hotkeys.commands ? launch-wofi);
            pkgs.runCommand "navigation-${host}" { } "touch $out";
        }) hosts
        ++ map (host: {
          name = "graphics-${host}";
          value =
            let
              cfg = self.homeConfigurations.${host}.config;
              gl = cfg.targets.genericLinux.nixGL;
              sites = cfg.programs.firefoxpwa.profiles."01J00000000000000000000000".sites;
              research = host != "laptop-xps-2in1";
            in
            assert cfg.targets.genericLinux.enable;
            assert !cfg.targets.genericLinux.gpu.enable;
            assert gl.defaultWrapper == "mesa";
            assert !gl.vulkan.enable;
            assert gl.packages.${system}.nixGLIntel.drvPath == nixGL.packages.${system}.nixGLIntel.drvPath;
            assert cfg.programs.firefox.configPath == ".mozilla/firefox";
            assert cfg.programs.firefox.policies.DisableAppUpdate;
            assert cfg.programs.firefox.policies.ExtensionSettings ? "zotero@chnm.gmu.edu";
            assert builtins.length (builtins.attrNames sites) == 6;
            assert cfg.programs.vscode.enable == research;
            pkgs.runCommand "graphics-${host}" { } ''
              grep -q nixGLCombinedWrapper-Intel ${cfg.programs.firefox.finalPackage}/bin/firefox
              grep -q nixGLCombinedWrapper-Intel ${cfg.programs.firefoxpwa.package}/bin/firefoxpwa
              test -x ${cfg.programs.firefoxpwa.package}/share/firefoxpwa/runtime/firefox
              touch "$out"
            '';
        }) hosts
        ++ map (host: {
          name = "wrapped-apps-${host}";
          value =
            let
              cfg = self.homeConfigurations.${host}.config;
              research = host != "laptop-xps-2in1";
              byName = prefix: builtins.filter (p: nixpkgs.lib.hasPrefix prefix (p.name or "")) cfg.home.packages;
              byExact = name: builtins.filter (p: p.name == name) cfg.home.packages;
              zotero = nixpkgs.lib.head (byName "zotero-");
              fiji = nixpkgs.lib.head (byName "fiji-");
              qupath = nixpkgs.lib.head (byExact "qupath");
              bitwarden = nixpkgs.lib.head (byName "bitwarden-desktop-");
              spiced = cfg.programs.spicetify.spicedSpotify;
              zoteroWrapped = cfg.lib.nixGL.wrap pkgs.zotero;
              obsidianWrapped = cfg.lib.nixGL.wrap pkgs.obsidian;
              vscodeWrapped = cfg.lib.nixGL.wrap pkgs.vscode;
            in
            # Application-local Mesa integration, verified on the physical
            # hosts per docs/application-modules.md. Wrapped packages keep
            # their original names, so identity is asserted by derivation and
            # the launcher scripts are inspected for the routing itself.
            # Name-prefix filters, the ESR string and the launcher-path
            # regexes below intentionally fail loudly on every nixpkgs/ESR pin
            # bump: update them in lockstep with the pin when they break.
            assert pkgs.config.permittedInsecurePackages == [ "firefox-esr-140-bin-unwrapped-140.17.0esr" ];
            assert zotero.drvPath == zoteroWrapped.drvPath;
            assert builtins.length (byName "zotero-") == 1;
            assert cfg.programs.obsidian.package.drvPath == obsidianWrapped.drvPath;
            assert builtins.any (p: p.drvPath == obsidianWrapped.drvPath) cfg.home.packages;
            assert research -> cfg.programs.vscode.package.drvPath == vscodeWrapped.drvPath;
            assert research -> builtins.length (byName "fiji-") == 1;
            assert research -> builtins.length (byExact "qupath") == 1;
            assert !research -> byName "fiji-" == [ ];
            assert !research -> byExact "qupath" == [ ];
            # The final Spicetify client and Bitwarden stay unwrapped by
            # evidence-backed decision: the apps disable GPU rendering
            # themselves and no wrapper may change that.
            assert builtins.any (p: p.drvPath == spiced.drvPath) cfg.home.packages;
            assert builtins.length (byName "bitwarden-desktop-") == 1;
            pkgs.runCommand "wrapped-apps-${host}" { } ''
              set -eu
              # Zotero: the single launcher routes through the pinned Mesa
              # wrapper and keeps its desktop entry and URL forwarding.
              grep -q nixGLCombinedWrapper-Intel ${zotero}/bin/zotero
              grep -q 'Exec=zotero' ${zotero}/share/applications/zotero.desktop
              # Obsidian: the native module's GUI and CLI bins both route
              # through Mesa; no duplicate unwrapped package exists.
              grep -q nixGLCombinedWrapper-Intel ${obsidianWrapped}/bin/obsidian
              grep -q nixGLCombinedWrapper-Intel ${obsidianWrapped}/bin/obsidian-cli
              # Spotify: the final themed client stays unwrapped. Guard the
              # file's existence so a future spicetify output-layout change
              # fails this check instead of passing silently.
              test -e ${spiced}/bin/spotify
              if grep -q nixGLCombinedWrapper-Intel ${spiced}/bin/spotify; then
                echo "unexpected nixGL wrap in the final themed Spotify client" >&2
                exit 1
              fi
              # Bitwarden: unwrapped and its core-dump restriction intact.
              if grep -q nixGLCombinedWrapper-Intel ${bitwarden}/bin/bitwarden; then
                echo "unexpected nixGL wrap in Bitwarden Desktop" >&2
                exit 1
              fi
              grep -q 'ulimit -c 0' ${bitwarden}/bin/bitwarden
              ${nixpkgs.lib.optionalString research ''
                # VS Code: research-only, launcher routes through Mesa.
                grep -q nixGLCombinedWrapper-Intel ${vscodeWrapped}/bin/code
                # Fiji: the launcher routes through Mesa, and the overridden
                # original launcher prepends the pinned libxxf86vm library
                # path after the nixGL setup, matching the successful trial.
                grep -q nixGLCombinedWrapper-Intel ${fiji}/bin/fiji
                fiji_orig=$(grep -o '/nix/store/[a-z0-9]*-fiji-[0-9-]*/bin/fiji' ${fiji}/bin/fiji | head -n1)
                test -n "$fiji_orig"
                grep -qi 'xxf86vm' "$fiji_orig"
                # QuPath: the fix lives inside the FHS boundary. The namespace
                # carries libXxf86vm and the Mesa DRI drivers, and its profile
                # exports the Mesa driver paths before QuPath runs.
                rootfs=$(grep -o '/nix/store/[a-z0-9]*-qupath-fhsenv-rootfs' ${qupath}/bin/qupath | head -n1)
                test -n "$rootfs"
                test -e "$rootfs/usr/lib64/libXxf86vm.so.1"
                test -e "$rootfs/usr/lib64/dri/iris_dri.so"
                grep -q 'LIBGL_DRIVERS_PATH' "$rootfs/etc/profile"
                grep -q -- '-mesa-' "$rootfs/etc/profile"
              ''}
              touch "$out"
            '';
        }) hosts
        ++ [
          {
            name = "runtime-ownership";
            value = pkgs.runCommand "kubuntu-runtime-ownership" { } ''
              bash ${./scripts/check-runtime-ownership} ${
                builtins.concatStringsSep " " (
                  map (host: toString self.homeConfigurations.${host}.config.home.path) hosts
                )
              }
              touch "$out"
            '';
          }
        ]
        ++ map (host: {
          name = "bitwarden-vicinae-${host}";
          value =
            let
              cfg = self.homeConfigurations.${host}.config;
              socket = "/home/jonas/.bitwarden-ssh-agent.sock";
              palette = import ./home/desktop/catppuccin-palette.nix;
              flavor = cfg.desktop.theme.catppuccin.flavor;
              extensionInstalled = builtins.any (
                p: p.drvPath == vicinaeExtensions.bitwarden.drvPath
              ) cfg.programs.vicinae.extensions;
              wlCopyPath = "${pkgs.wl-clipboard}/bin/wl-copy";
              rbwInstalled = builtins.any (p: p.name == pkgs.rbw.name) cfg.home.packages;
              vicinaeWrapped = cfg.lib.nixGL.wrap vicinae.packages.${system}.default;
            in
            assert cfg.programs.vicinae.enable;
            assert cfg.programs.vicinae.systemd.enable;
            assert cfg.programs.vicinae.systemd.autoStart;
            assert builtins.any (
              rule:
              rule.description == "rbw pinentry dialog"
              && rule.match.window-class.value == "pinentry"
              && rule.match.window-class.type == "substring"
              && rule.apply.above.value
              && rule.apply.above.apply == "force"
              && rule.apply.acceptfocus.value
              && rule.apply.fsplevel.value == 0
            ) cfg.programs.plasma.window-rules;
            assert cfg.programs.vicinae.package.drvPath == vicinaeWrapped.drvPath;
            assert extensionInstalled;
            assert rbwInstalled;
            assert cfg.programs.vicinae.systemd.environment.VICINAE_WL_COPY == wlCopyPath;
            assert cfg.programs.vicinae.settings.providers.clipboard.preferences.ignorePasswords;
            assert builtins.all (name: builtins.hasAttr ("catppuccin-" + name) cfg.programs.vicinae.themes) (
              builtins.attrNames palette
            );
            assert cfg.programs.vicinae.settings.theme.light.name == "catppuccin-" + flavor;
            assert cfg.programs.vicinae.settings.theme.dark.name == "catppuccin-" + flavor;
            assert
              cfg.programs.vicinae.settings.providers."@bl4zee1g/${
                vicinae-extensions.packages.${system}.bitwarden.name
              }".preferences.rbwPath == "${pkgs.rbw}/bin/rbw";
            assert cfg.home.sessionVariables.SSH_AUTH_SOCK == socket;
            assert
              cfg.xdg.configFile."environment.d/10-bitwarden-ssh-agent.conf".text == "SSH_AUTH_SOCK=${socket}\n";
            assert cfg.programs.plasma.hotkeys.commands.launch-bitwarden.key == "Meta+G";
            assert
              cfg.programs.plasma.shortcuts."services/plasma-manager-commands.desktop".launch-bitwarden
              == "Meta+G";
            assert nixpkgs.lib.hasSuffix (
              "/bin/vicinae cmd launch @bl4zee1g/"
              + vicinae-extensions.packages.${system}.bitwarden.name
              + ":browse-vault"
            ) cfg.programs.plasma.hotkeys.commands.launch-bitwarden.command;
            pkgs.runCommand "bitwarden-vicinae-${host}" { } ''
              test -x ${vicinaeWrapped}/bin/vicinae
              grep -q nixGLCombinedWrapper-Intel ${vicinaeWrapped}/bin/vicinae
              test -x ${wlCopyPath}
              grep -R -F -- 'VICINAE_WL_COPY' ${vicinaeExtensions.bitwarden}
              grep -R -F -- '--sensitive' ${vicinaeExtensions.bitwarden}
              if grep -R -F -- 'Clipboard.copy(' ${vicinaeExtensions.bitwarden}; then
                echo "unmarked Bitwarden clipboard copy path remains" >&2
                exit 1
              fi
              touch "$out"
            '';
        }) hosts
        ++ [
          {
            name = "bitwarden-vicinae-bmrc-exclusion";
            value =
              let
                packages = self.homeConfigurations.bmrc-hpc.config.home.packages;
              in
              assert
                !(builtins.any (
                  p: p.name == pkgs.rbw.name || nixpkgs.lib.hasPrefix "vicinae-" (p.name or "")
                ) packages);
              pkgs.runCommand "bitwarden-vicinae-bmrc-exclusion" { } "touch $out";
          }
        ]
      );
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          ansible
          ansible-lint
          bashInteractive
          shellcheck
          shfmt
          nixfmt-tree
          yamllint
          (python3.withPackages (ps: [ ps.pyyaml ]))
        ];
      };
    };
}
