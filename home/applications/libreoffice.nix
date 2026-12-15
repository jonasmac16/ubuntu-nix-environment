{ config, pkgs, ... }:

let
  flavor = config.desktop.theme.catppuccin.flavor;
  themeName = "catppuccin-${flavor}-peach";

  themeAssets = {
    latte = {
      soc = ./libreoffice-theme/latte/catppuccin-latte-peach.soc;
      xcu = ./libreoffice-theme/latte/catppuccin-latte-peach.xcu;
    };
    frappe = {
      soc = ./libreoffice-theme/frappe/catppuccin-frappe-peach.soc;
      xcu = ./libreoffice-theme/frappe/catppuccin-frappe-peach.xcu;
    };
    macchiato = {
      soc = ./libreoffice-theme/macchiato/catppuccin-macchiato-peach.soc;
      xcu = ./libreoffice-theme/macchiato/catppuccin-macchiato-peach.xcu;
    };
    mocha = {
      soc = ./libreoffice-theme/mocha/catppuccin-mocha-peach.soc;
      xcu = ./libreoffice-theme/mocha/catppuccin-mocha-peach.xcu;
    };
  };

  selectedTheme = themeAssets.${flavor};

  writingToolOxt = pkgs.fetchurl {
    name = "WritingTool-26.10.oxt";
    url = "https://writingtool.org/writingtool/releases/WritingTool-26.10.oxt";
    sha256 = "22002f803654856f78e16e72b18905e32f92184d83db3a08f7557b496de29eae";
  };
in
{
  programs.libreoffice = {
    enable = true;

    # Use the Qt build for Kubuntu Plasma; its desktop runtime remains
    # distro-owned.
    package = pkgs.libreoffice-qt;
  };

  home.packages = with pkgs; [
    hunspellDicts.de_DE
    hunspellDicts.en_GB-ize
  ];

  # Stage WritingTool and the selected Catppuccin assets. Profile changes are
  # explicit, user-invoked actions; Home Manager never edits
  # registrymodifications.xcu.
  home.file = {
    ".local/share/writingtool/WritingTool-26.10.oxt".source = writingToolOxt;
    ".local/share/catppuccin-libreoffice/${themeName}.soc".source = selectedTheme.soc;
    ".local/share/catppuccin-libreoffice/${themeName}.xcu".source = selectedTheme.xcu;
    ".local/share/catppuccin-libreoffice/apply-theme.py".source =
      ../../scripts/apply-libreoffice-theme.py;
  };
}
