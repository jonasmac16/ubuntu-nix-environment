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
    kara-source = {
      # Pinned by revision so the lock keeps the exact upstream source even
      # though the default branch moves. Kara has no Kubuntu package; by the
      # repository owner's decision it is built and managed from Nix (see
      # the overlay below and home/plasma.nix).
      url = "github:dhruv8sh/kara/64a843c82cfca7e278727aede3801a04dd95556c";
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
      kara-source,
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
          # Two extensions are managed from Nix because no Kubuntu package
          # exists for them, by the repository owner's explicit decision:
          #
          #  - Kara and Panel Colorizer ship native Qt plugins compiled
          #    against the pinned Nix Qt/KF6/Plasma. Distro Plasma loads
          #    them as a documented, deliberate exception: plasma-manager's
          #    panel module installs the widget packages into home.packages
          #    automatically, and home/plasma.nix wires the QML import path
          #    through Plasma's own plasma-workspace/env mechanism (the same
          #    route as Kara's upstream install script). Live loading on the
          #    target Plasma 6.6 host remains a mandatory verification step,
          #    recorded in docs/kubuntu-migration.md.
          #
          #  - plasmusic-toolbar is pure data and its automatic profile
          #    install stays neutralized: it is linked as user data in
          #    home/plasma.nix instead, so no duplicate copy lands in the
          #    profile's share directory.
          (_: prev: {
            # Nixpkgs' Kara 1.0.0 does not build against Plasma 6.8 (it
            # still includes the removed taskmanager header); the pinned
            # upstream revision carries the current API fixes.
            kara = prev.kara.overrideAttrs {
              version = "1.0.0-unstable-${kara-source.shortRev}";
              src = kara-source;
            };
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
          home-config =
            pkgs.runCommand "home-config"
              {
                nativeBuildInputs = [ pkgs.python3 ];
              }
              ''
                python ${./scripts/check-home-config.py} ${self.homeConfigurations.laptop-xps.activationPackage}
                touch $out
              '';
          # Validates the extension/asset layout of the built generation:
          # the Nix-managed native extensions' manifests and plugin
          # linkage, the data-only plasmoid and KWin script manifests with
          # their exact applet IDs, the linked user data files, the
          # wallpaper decode and the hotkey command desktop entry.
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
