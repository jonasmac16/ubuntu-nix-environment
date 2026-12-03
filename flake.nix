{
  description = "Kubuntu workstation configuration for Jonas";

  inputs = {
    nixpkgs.url = "git+https://github.com/NixOS/nixpkgs?ref=nixpkgs-unstable&shallow=1";
    home-manager = {
      url = "git+https://github.com/nix-community/home-manager?ref=master";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    plasma-manager = {
      url = "github:nix-community/plasma-manager/trunk";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.home-manager.follows = "home-manager";
    };
    kwin-scripts = {
      url = "git+https://gitlab.com/carmanaught/kwin-scripts.git?rev=eb3dd9bcc0276d6a36bab8fb49fc2e061f9ac874";
      flake = false;
    };
    nokara-source = {
      # Pinned by revision so the lock keeps the exact upstream source even
      # though the default branch moves. Nokara is a pure-data Plasma applet
      # (QML/JavaScript only, no native library), so it is installed as
      # pinned user data through Home Manager (see home/plasma.nix).
      url = "github:n3thshan/nokara/bf0d003b856bfdb8b43d6767488e794bfbb03c2d";
      flake = false;
    };
    window-title = {
      url = "github:harunkrl/plasma6-window-title-applet";
      flake = false;
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      home-manager,
      plasma-manager,
      nokara-source,
      kwin-scripts,
      window-title,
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
          #    automatically, and home/plasma.nix wires the QML import path
          #    through Plasma's own plasma-workspace/env mechanism. Live
          #    loading on the target Plasma 6.6 host remains a mandatory
          #    verification step, recorded in docs/kubuntu-migration.md.
          #
          #  - plasmusic-toolbar is pure data and its automatic profile
          #    install stays neutralized: it is linked as user data in
          #    home/plasma.nix instead, so no duplicate copy lands in the
          #    profile's share directory.
          (_: prev: {
            plasmusic-toolbar = prev.runCommand "plasma-manager-widget-neutralized" { } "mkdir -p $out";
            # The data-only plasmoid files for the user data link in
            # home/plasma.nix. The nixpkgs package is a stdenvNoCC copy of
            # the pinned upstream v4.3.1 source with no runtime
            # dependencies; only its data files are consumed.
            plasmusic-toolbar-data = prev.plasmusic-toolbar;
          })
        ];
      };
      hosts = [
        "workstation-orcrb"
        "laptop-xps"
        "laptop-xps-2in1"
      ];
      homeFor =
        hostname:
        home-manager.lib.homeManagerConfiguration {
          inherit pkgs;
          extraSpecialArgs = {
            inherit hostname;
            windowTitleSource = window-title;
            kwinScriptsSource = kwin-scripts;
            nokaraSource = nokara-source;
          };
          modules = [
            plasma-manager.homeModules.plasma-manager
            ./home/common.nix
            ./home/hosts/${hostname}.nix
          ];
        };
    in
    {
      homeConfigurations = builtins.listToAttrs (
        map (hostname: {
          name = hostname;
          value = homeFor hostname;
        }) hosts
      );

      packages.${system}.home-manager = home-manager.packages.${system}.home-manager;
      formatter.${system} = pkgs.nixfmt;
      checks.${system} =
        builtins.listToAttrs (
          map (hostname: {
            name = hostname;
            value = self.homeConfigurations.${hostname}.activationPackage;
          }) hosts
        )
        // {
          # Exercises the generated Home Manager configuration against the
          # activation package: no Nix KDE runtime in the profile, generated
          # startup scripts reference only distro commands, and the pinned
          # KConfig writer is idempotent and produces the intended kwinrc,
          # kwinrulesrc, kglobalshortcutsrc, kdeglobals, konsolerc and katerc
          # content. No activation or live desktop is involved.
          # home-config =
          #   pkgs.runCommand "home-config"
          #     {
          #       nativeBuildInputs = [ pkgs.python3 ];
          #     }
          #     ''
          #       python ${./scripts/check-home-config.py} ${self.homeConfigurations.laptop-xps.activationPackage}
          #       touch $out
          #     '';
          # Evaluate the selected workspace template, assignments and all
          # three numeric shortcut families for each host without activation.
          workspace-templates =
            let
              expected = {
                workstation-orcrb = "research";
                laptop-xps = "compact";
                laptop-xps-2in1 = "minimal";
              };
              profiles = import ./home/plasma-workspace-profiles.nix;
              applications = import ./home/plasma-workspace-applications.nix;
              valid =
                hostname:
                let
                  cfg = self.homeConfigurations.${hostname}.config;
                  plasma = cfg.programs.plasma;
                  profile = profiles.${expected.${hostname}};
                  names = map (desktop: desktop.name) profile.desktops;
                  count = builtins.length names;
                  shortcuts = plasma.shortcuts.kwin;
                  rules = plasma.window-rules;
                  assignments = builtins.filter (rule: rule.apply ? desktops) rules;
                  checkDesktop =
                    n: desktop:
                    builtins.all (
                      app:
                      builtins.any (
                        rule:
                        rule.description == "Workspace: ${desktop.name} / ${app}"
                        && rule.apply.desktops.value == "Desktop_${toString n}"
                        && rule.apply.desktops.apply == "initially"
                        && rule.match.window-types == 1
                      ) assignments
                    ) desktop.apps;
                in
                cfg.desktop.workspaces.profile == expected.${hostname}
                && plasma.kwin.virtualDesktops.names == names
                && plasma.kwin.virtualDesktops.rows == profile.rows
                && (builtins.head rules).description == "Wofi launcher"
                && builtins.length assignments == builtins.length (builtins.attrNames applications)
                && builtins.all (x: x) (nixpkgs.lib.imap1 checkDesktop profile.desktops)
                && builtins.all (
                  n:
                  let
                    key = if n == 10 then "0" else toString n;
                    binding = modifier: if n <= count then "${modifier}+${key}" else [ ];
                  in
                  shortcuts."Switch to Desktop ${toString n}" == binding "Meta"
                  && shortcuts."Window to Desktop ${toString n}" == binding "Meta+Ctrl"
                  && shortcuts."Move with Window to Desktop ${toString n}" == binding "Meta+Shift"
                ) (nixpkgs.lib.range 1 10);
            in
            assert builtins.all valid hosts;
            pkgs.runCommand "workspace-templates" { } "touch $out";
          # Validates the extension/asset layout of the built generation:
          # the Nix-managed native extension's manifest and plugin linkage,
          # the data-only plasmoid and KWin script manifests with their exact
          # applet IDs, the linked user data files, the wallpaper decode and
          # the hotkey command desktop entry.
          desktop-assets =
            pkgs.runCommand "desktop-assets"
              {
                nativeBuildInputs = [
                  (pkgs.python3.withPackages (p: [ p.pillow ]))
                  pkgs.desktop-file-utils
                  pkgs.glibc.bin
                ];
              }
              ''
                python ${./scripts/check-assets.py} ${self.homeConfigurations.laptop-xps.activationPackage} ${self.homeConfigurations.laptop-xps.config.programs.plasma.workspace.wallpaper}
                touch $out
              '';
        };
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          ansible
          ansible-lint
          shellcheck
          shfmt
          nixfmt
          yamllint
          python3
        ];
      };
    };
}
