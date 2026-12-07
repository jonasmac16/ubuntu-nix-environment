{ pkgs, ... }:
{
  programs.git = {
    enable = true;
    settings = {
      alias = {
        ci = "commit";
        cl = "clone";
        co = "checkout";
        graph = "log --color --graph --pretty=format:'%C(#bd93f9)%h%Creset - %C(#f1fa8c)%d%Creset %s %C(#50fa7b)(%cr)%Creset %C(#8be9fd)<%an>%Creset' --abbrev-commit";
      };
      init.defaultBranch = "main";
      pull.rebase = false;
      diff.colorMoved = "default";
      color.ui = "auto";
      color.branch = {
        current = "magenta";
        local = "white";
        remote = "cyan";
      };
      color.diff = {
        meta = "yellow";
        frag = "magenta";
        old = "red";
        new = "green";
      };
      color.status = {
        added = "green";
        changed = "yellow";
        untracked = "cyan";
      };
    };
    ignores = [
      "*.log"
      "*.out"
      ".DS_Store"
      "result*"
    ];
  };
  home.packages = [ pkgs.git ];
}
