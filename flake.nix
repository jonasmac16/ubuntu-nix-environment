{
  description = "Ubuntu workstation configuration for Jonas";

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
    kara-source = {
      url = "github:dhruv8sh/kara";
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
      kara-source,
    }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
        config.allowUnfree = true;
        # Explicitly approved for Zotero 10.0.4's bundled engine. Remove this
        # exact exception once Zotero moves to a supported ESR; never wildcard it.
        config.permittedInsecurePackages = [ "firefox-esr-140-bin-unwrapped-140.17.0esr" ];
        # Kara 1.0.0 in nixpkgs still imports the removed X11 task model.
        # Upstream master has the Plasma 6.8 Wayland/API fixes.
        overlays = [
          (_: prev: {
            kara = prev.kara.overrideAttrs {
              version = "1.0.0-unstable-${kara-source.shortRev}";
              src = kara-source;
            };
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
          desktop-smoke =
            pkgs.runCommand "desktop-smoke"
              {
                nativeBuildInputs = [
                  pkgs.python3
                  pkgs.dbus
                  pkgs.kdePackages.plasma-sdk
                  pkgs.xvfb-run
                ];
                SMOKE_DBUS_CONFIG = "${pkgs.dbus}/share/dbus-1/session.conf";
                FONTCONFIG_FILE = pkgs.makeFontsConf { fontDirectories = [ pkgs.noto-fonts ]; };
                __EGL_VENDOR_LIBRARY_FILENAMES = "${pkgs.mesa}/share/glvnd/egl_vendor.d/50_mesa.json";
                LIBGL_DRIVERS_PATH = "${pkgs.mesa}/lib/dri";
                XKB_CONFIG_ROOT = "${pkgs.xkeyboard_config}/share/X11/xkb";
              }
              ''
                python ${./scripts/smoke-plasma.py} ${self.homeConfigurations.laptop-xps.activationPackage}
                touch $out
              '';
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
                python ${./scripts/check-home-config.py} ${self.homeConfigurations.laptop-xps.activationPackage}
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
