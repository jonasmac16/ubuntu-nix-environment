{ config, ... }:
let
  palette = (import ../desktop/catppuccin-palette.nix).${config.desktop.theme.catppuccin.flavor};
in
{
  programs.git = {
    enable = true;
    settings = {
      alias = {
        ci = "commit";
        cl = "clone";
        co = "checkout";
        graph = "log --color --graph --pretty=format:'%C(${palette.mauve})%h%Creset - %C(${palette.yellow})%d%Creset %s %C(${palette.green})(%cr)%Creset %C(${palette.teal})<%an>%Creset' --abbrev-commit";
      };
      init.defaultBranch = "main";
      pull.rebase = false;
      diff.colorMoved = "default";
      color.ui = "auto";
      color.branch = {
        current = palette.mauve;
        local = palette.text;
        remote = palette.teal;
      };
      color.diff = {
        meta = palette.yellow;
        frag = palette.mauve;
        old = palette.red;
        new = palette.green;
      };
      color.status = {
        added = palette.green;
        changed = palette.yellow;
        untracked = palette.teal;
      };
    };
    ignores = [
      "*.log"
      "*.out"
      ".DS_Store"
      "result*"
    ];
  };
}
