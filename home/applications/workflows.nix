{ pkgs, ... }:
{
  # Apptainer is installed by Ansible; Ubuntu owns the container runtime
  # and its integration with kernel namespaces and security policy.
  home.packages = [ pkgs.nextflow ];
}
