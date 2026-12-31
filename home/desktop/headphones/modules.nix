{
  devices,
  profileFor ? (digest: ./profiles + "/${digest}.txt"),
}:
let
  moduleFor =
    address:
    let
      device = devices.${address};
      digest = device.sha256;
      identity = builtins.replaceStrings [ ":" ] [ "_" ] address;
      name = "headphone-eq." + identity;
      profile = profileFor digest;
    in
    assert builtins.match "[0-9A-F]{2}(:[0-9A-F]{2}){5}" address != null;
    assert builtins.match "bluez_output[.]${identity}[.][A-Za-z0-9_-]+" device.node != null;
    assert builtins.match "[0-9a-f]{64}" digest != null;
    assert builtins.hashFile "sha256" profile == digest;
    {
      name = "libpipewire-module-parametric-equalizer";
      # A missing distro module must not prevent the audio server starting.
      flags = [
        "ifexists"
        "nofail"
      ];
      args = {
        "equalizer.filepath" = "${profile}";
        "equalizer.description" = device.model + " EQ";
        "audio.channels" = 2;
        "audio.position" = [
          "FL"
          "FR"
        ];
        "capture.props" = {
          "node.name" = name + ".sink";
          "media.class" = "Audio/Sink";
          "node.virtual" = true;
          "priority.session" = -10000;
          "filter.smart" = true;
          "filter.smart.name" = name;
          "filter.smart.targetable" = false;
          "filter.smart.target" = {
            "api.bluez5.address" = address;
            "media.class" = "Audio/Sink";
            "api.bluez5.profile" = "a2dp-sink";
          };
        };
        "playback.props" = {
          "node.name" = name + ".output";
          "node.passive" = true;
          "node.dont-fallback" = true;
          "node.linger" = true;
          "stream.dont-remix" = true;
        };
      };
    };
in
map moduleFor (builtins.attrNames devices)
