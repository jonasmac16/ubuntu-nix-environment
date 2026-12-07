{ pkgs, ... }:
{
  home.packages = [ pkgs.pueue ];
  programs.bash.shellAliases.pq = "${pkgs.pueue}/bin/pueue";
}
