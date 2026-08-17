# Ubuntu Nix Environment

Minimal graphical workstation configuration for user `jonas` on three local hosts:

- `workstation-orcrb`: Intel CPU with NVIDIA RTX 5060 Ti
- `laptop-xps`: XPS laptop with integrated graphics
- `laptop-xps-2in1`: Dell XPS 13 7390 2-in-1 with integrated graphics

The first implementation uses Ansible for `greetd` + Cage + `gtkgreet`, and Home Manager for a minimal Sway session with Foot. Run commands on the target host:

```sh
./scripts/bootstrap
./scripts/apply <hostname>
```

The bootstrap script installs the official multi-user Nix installation when needed. It does not install NVIDIA drivers yet; the driver package must be selected from the target Ubuntu release. Touchscreen and tablet behavior remain isolated to the verified 2-in-1 host.
