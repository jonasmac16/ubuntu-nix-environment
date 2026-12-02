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
          # One extension is managed from Nix because no Kubuntu package
          # exists upstream, by the repository owner's explicit decision:
          #
          #  - Panel Colorizer ships a native Qt plugin compiled against
          #    the pinned Nix Qt/KF6/Plasma. Distro Plasma loads it as a
          #    documented, deliberate exception: plasma-manager's panel
          #    module installs the widget package into home.packages
          #    automatically, and home/plasma.nix wires the QML import path
          #    through Plasma's own plasma-workspace/env mechanism. Live
          #    loading on the target Plasma 6.6 host remains a mandatory
          #    verification step, recorded in docs/kubuntu-migration.md.
          #
          #  - Kara follows the distro-native route instead: it is built
          #    into a .deb against the installed Kubuntu Qt/KF6/Plasma/KWin
          #    stack from the pinned source in packaging/kara/source.env
          #    (scripts/build-kara-deb) and installed by the administrator
          #    before apply. The panel still declares the org.dhruv8sh.kara
          #    applet ID, so plasma-manager's known-widget mapping below
          #    keeps trying to install a Nix kara package; the overlay
          #    neutralizes it into an empty package exactly like
          #    plasmusic-toolbar, so no Kara file or /nix/store RUNPATH
          #    lands in the profile and distro plasmashell loads only the
          #    distro-packaged plugin.
          #
          #  - plasmusic-toolbar is pure data and its automatic profile
          #    install stays neutralized: it is linked as user data in
          #    home/plasma.nix instead, so no duplicate copy lands in the
          #    profile's share directory.
          (_: prev: {
            # Empty neutralizer for plasma-manager's automatic
            # org.dhruv8sh.kara widget-package install; the real plugin is
            # the Kubuntu-native .deb (see the comment above and
            # packaging/kara/source.env).
            kara = prev.runCommand "plasma-manager-widget-neutralized" { } "mkdir -p $out";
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
          # activation package: no Nix KDE runtime in the profile beyond the
          # one sanctioned native extension (Panel Colorizer), generated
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
          # the Nix-managed native extension's (Panel Colorizer) manifest
          # and plugin linkage, the rejection of any Kara plasmoid or QML
          # module from the profile while the panel layout keeps the
          # org.dhruv8sh.kara applet ID (the widget itself is the
          # Kubuntu-native .deb), the data-only plasmoid and KWin script
          # manifests with their exact applet IDs, the linked user data
          # files, the wallpaper decode and the hotkey command desktop entry.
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
