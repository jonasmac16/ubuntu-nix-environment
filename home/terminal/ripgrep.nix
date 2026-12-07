{ dracula, ... }:
{
  programs.ripgrep = {
    enable = true;
    arguments = [
      "--colors=line:style:bold"
      "--colors=match:fg:magenta"
      "--colors=path:fg:cyan"
      "--max-columns-preview"
      "--smart-case"
    ];
  };
}
