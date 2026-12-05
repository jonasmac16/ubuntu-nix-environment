{ ... }:
{
  # Disabled until NAS is available and the matching Ansible tasks are enabled.
  # home.file."NAS/NFS".source = config.lib.file.mkOutOfStoreSymlink "/mnt/nas/nfs";
  # home.file."NAS/SMB".source = config.lib.file.mkOutOfStoreSymlink "/mnt/nas/smb";
}
