{
  # Kubuntu owns the PipeWire/pipewire-pulse runtime. Home Manager only
  # contributes this user-scoped drop-in to create a virtual, speaker-free
  # output for hybrid meetings. It does not change the normal default route.
  xdg.configFile."pipewire/pipewire-pulse.conf.d/yogurt-hybrid-silent-sink.conf".text = ''
    pulse.cmd = [
      {
        cmd = "load-module"
        args = "module-null-sink sink_name=yogurt_hybrid_silent sink_properties=device.description=Yogurt_Hybrid_Silent_Output"
        flags = [ ]
      }
    ]
  '';
}
