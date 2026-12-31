# Bluetooth headphone EQ (candidate; not live validated)

The shared desktop Home Manager module writes a PipeWire user configuration
fragment only. It does not install PipeWire, WirePlumber or BlueZ, change
Bluetooth settings, or start another audio server. BMRC HPC does not import
the module. The initial registry is empty until a real A2DP node and validated
profile are supplied.

## Runtime discovery (read-only)

On a real Kubuntu 26.04 desktop in its normal graphical session, run:

```sh
dpkg-query -W pipewire pipewire-bin pipewire-pulse wireplumber bluez libspa-0.2-bluetooth
pipewire --version
wireplumber --version
systemctl --user is-active pipewire pipewire-pulse wireplumber
find /usr/lib -name libpipewire-module-parametric-equalizer.so -print
python3 scripts/enroll-headphones discover
```

Connect the already-paired headphones using KDE's normal Bluetooth UI and
select the stereo A2DP profile first. The helper lists only observed
`Audio/Sink` nodes with `api.bluez5.profile=a2dp-sink` and an address-bearing
BlueZ node name consistent with its `api.bluez5.address` property. If no node appears, inspect `wpctl status` and the relevant
node's `wpctl inspect ID` locally; do not guess a name or weaken the match.
The output includes the Bluetooth address: redact it before sharing publicly.

## Q45 profile preparation

Use the [approved AutoEq measurement](https://github.com/jaakkopasanen/AutoEq/blob/master/measurements/oratory1990/data/over-ear/Anker%20Soundcore%20Space%20Q45%20%28ANC%20on%29.csv)
and AutoEq's [documented workflow](https://github.com/jaakkopasanen/AutoEq#command-line-use).
Generate/export an Equalizer APO-style parametric EQ text file from that
measurement, not the raw CSV or a different Q45 preset. A proposed starting
target is Harman over-ear 2018; confirm the actual target and bass preference
before generation. Record the exact AutoEq revision, target file and all
optimizer/settings values (including sample rate and bass/treble adjustments).
Preserve the generated preamp and attribution/license. No coefficients
have been generated in this branch yet.

## Enrollment

The helper is a repository maintenance command using distro Python 3.
Create a local JSON metadata file with the following keys, filling in the
actual values (not placeholders):

```json
{
  "measurement": "Anker Soundcore Space Q45 (ANC on)",
  "source_url": "https://github.com/jaakkopasanen/AutoEq/blob/REVISION/measurements/oratory1990/data/over-ear/Anker%20Soundcore%20Space%20Q45%20%28ANC%20on%29.csv",
  "source_revision": "EXACT_40_CHARACTER_GIT_REVISION",
  "target": "ACTUAL_TARGET",
  "generation": "ACTUAL_GENERATION_SETTINGS",
  "mode": "ANC on; manually enabled",
  "attribution_license": "ACTUAL_SOURCE_ATTRIBUTION_AND_LICENSE"
}
```

Run `python3 scripts/enroll-headphones discover` to identify the exact node.
Then substitute its name and the local profile/metadata paths:

```sh
python3 scripts/enroll-headphones enroll --node 'OBSERVED_NODE' \
  --model 'Anker Soundcore Space Q45' --profile /path/to/eq.txt \
  --metadata /path/to/provenance.json --dry-run
```

Repeat without `--dry-run` only after reviewing the diff, and type YES to
confirm. An existing registration requires `--replace` plus confirmation;
an identical registration is a no-op. The original profile is stored by
checksum, allowing different devices to share it. Old unreferenced profiles
are retained for rollback and can be removed manually after review.
The registry update is atomic; an interrupted import may leave an unreferenced
profile file, never a partially written registration. The helper does not
activate, commit, push, or pair devices. **The repository is public: do not
commit an actual Bluetooth address without deciding to disclose it.**
Keep the registration local until that decision is made.

Run `python3 scripts/enroll-headphones validate` and `./scripts/check` before
any deployment. The parser accepts 1–20 active PK/LSC/HSC filters with an
explicit non-positive preamp and bounded numeric values. It does not certify
combined response headroom or hardware clipping; check the exported curve and
live audio. ANC must be enabled manually.

## Routing candidate and live acceptance

The candidate uses PipeWire's parametric-equalizer module (available upstream
since 1.0.6) and WirePlumber 0.5.13's built-in smart filter policy, not a
custom daemon. The EQ sink is a virtual graph node; select the **physical**
headphone output in KDE, not the internal EQ sink. WirePlumber should insert
the filter when a stream targets the registered Bluetooth address and A2DP sink profile. The observed node name
is retained for audit but is not used as the routing key, so a changed node
suffix does not silently select a different device. It does not
force the headphones to become the default or override deliberate output
selection. The playback side is passive, refuses fallback and lingers for
reconnection. The filter has a low session priority and is not directly
targetable by policy. The actual default-node/UI behaviour and reconnection
must be verified; the source policy alone cannot establish that the sink
never becomes a stale default.

References:
- [WirePlumber 0.5.13 smart filters](https://github.com/PipeWire/wireplumber/blob/0.5.13/docs/rst/policies/smart_filters.rst)
- [WirePlumber 0.5.13 filter target hook](https://github.com/PipeWire/wireplumber/blob/0.5.13/src/scripts/linking/find-filter-target.lua)
- [PipeWire parametric EQ module](https://docs.pipewire.org/1.2/page_module_parametric_equalizer.html)

After separate deployment authorization, activate via the normal repository
workflow and start a fresh session. Run `./scripts/check-kubuntu` to check
the installed fragment, profile paths and distro module. Inspect `wpctl status`, `pw-link -l`,
`pw-dump` and `journalctl --user -u pipewire -u wireplumber -b`. Confirm
the actual graph: application -> EQ sink -> EQ output -> Q45, with no link
to other sinks. Test stereo, preamp/headroom, normal playback, disconnect
while playing, reconnect, suspend/resume, A2DP/HFP changes, other outputs,
multiple streams and deliberate output changes. Verify the default never
strands audio. If any check fails, disable the candidate and investigate a
safe selectable manual fallback before claiming completion. Do not deploy
this candidate broadly until the acceptance matrix passes.

## Rollback

Restore the previous devices.json (or remove the relevant address entry),
retain other entries, and review the diff. Restore the previous Home Manager
generation or activate the reviewed configuration only with deployment
authorization, then log out/in if needed. Select the normal physical output.
Do not purge WirePlumber state or modify the BlueZ pairing database.
