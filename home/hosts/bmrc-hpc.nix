{ lib, ... }:
{
  imports = [
    ../desktop/theme.nix
    ../profiles/hpc.nix
    ../shell/starship.nix
  ];
  home.username = lib.mkDefault "hpc-ci";
  home.homeDirectory = lib.mkDefault "/home/hpc-ci";
  home.stateVersion = "26.11";
  xdg.enable = true;
  targets.genericLinux.enable = false;
  programs.starship.enableBashIntegration = lib.mkForce false;
  programs.starship.enableZshIntegration = lib.mkForce false;
  programs.starship.settings = {
    format = lib.mkForce "$username$hostname$directory$git_branch\${custom.slurm}\${custom.modules}$nix_shell$python$conda$line_break$character";
    git_status.disabled = true;
    command_timeout = lib.mkForce 1500;
    directory.read_only = lib.mkForce " RO";
    character.success_symbol = lib.mkForce "[>](bold peach)";
    character.error_symbol = lib.mkForce "[>](bold red)";
    custom.slurm = {
      when = true;
      command = "/bin/bash ${../hpc/context.sh} slurm";
      shell = [
        "/bin/bash"
        "--noprofile"
        "--norc"
      ];
      format = "[$output](bold teal) ";
    };
    custom.modules = {
      when = "test -n \"$LOADEDMODULES\"";
      command = "/bin/bash ${../hpc/context.sh} modules";
      shell = [
        "/bin/bash"
        "--noprofile"
        "--norc"
      ];
      format = "[$output](bold yellow) ";
    };
  };
}
