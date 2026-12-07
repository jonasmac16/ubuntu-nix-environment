{
  lib,
  ...
}:
{
  options.desktop.theme.catppuccin.flavor = lib.mkOption {
    type = lib.types.enum [
      "latte"
      "frappe"
      "macchiato"
      "mocha"
    ];
    default = "mocha";
    description = "Catppuccin flavour shared by GTK, Plasma, terminals and desktop utilities.";
  };
}
