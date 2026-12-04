{ ... }:
{
  # PowerDevil controls display brightness independently of native TLP.
  # Apply the requested brightness whenever the power profile changes.
  programs.plasma.powerdevil = {
    AC.displayBrightness = 100;
    battery.displayBrightness = 40;
    lowBattery.displayBrightness = 40;
  };
}
