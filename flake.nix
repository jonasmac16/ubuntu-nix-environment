{
  description = "Ubuntu workstation configuration for Jonas";

  inputs = {
    nixpkgs.url = "git+https://github.com/NixOS/nixpkgs?ref=nixpkgs-unstable&shallow=1";
    home-manager = {
      url = "git+https://github.com/nix-community/home-manager?ref=master";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = { self, nixpkgs, home-manager }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
        config.allowUnfree = true;
      };
      hosts = [
        "workstation-orcrb"
        "laptop-xps"
        "laptop-xps-2in1"
      ];
      homeFor = hostname: home-manager.lib.homeManagerConfiguration {
        inherit pkgs;
        extraSpecialArgs = { inherit hostname; };
        modules = [
          ./home/common.nix
          ./home/hosts/${hostname}.nix
        ];
      };
    in {
      homeConfigurations = builtins.listToAttrs (map (hostname: {
        name = hostname;
        value = homeFor hostname;
      }) hosts);

      packages.${system}.home-manager = home-manager.packages.${system}.home-manager;
    };
}
