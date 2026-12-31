# PLAN.md — PipeWire headphone EQ and declarative enrollment

## Status and scope

- Base branch: `kubuntu`
- Base commit: `29b6adf9736203056c319f933f9cf514d242fba3`
- Feature branch: `feat/pipewire-headphone-eq`
- Status: plan prepared from repository investigation and owner-approved requirements. Implementation, merge and deployment are not authorized by this plan.
- This feature branch replaces the inherited root `PLAN.md` for this feature only. The existing plan remains unchanged on `kubuntu`.

## Approved requirements

1. Create a PipeWire EQ virtual output for the Anker Soundcore Space Q45 over Bluetooth.
2. Use the AutoEq oratory1990 measurement explicitly labelled `Anker Soundcore Space Q45 (ANC on)`. Assume ANC is enabled by the user; do not attempt to control or verify the headphones' ANC state.
3. Prefer automatic routing to the EQ sink when the Q45 is connected, if this can be implemented reliably with the distro-provided PipeWire/WirePlumber stack. Restore normal routing on disconnect. If reliable automatic routing is not feasible, retain a selectable manual EQ sink and document the limitation.
4. Provide a reusable helper to enroll additional headphones into the declarative setup. It must not pair Bluetooth devices or modify system-level Bluetooth configuration.
5. The helper should discover/inspect an already paired or connected device, accept/import a selected EQ profile, validate it, and generate/update declarative registration. Prefer a manual local profile import over building bespoke AutoEq search/download tooling.
6. Apply shared configuration to `workstation-orcrb`, `laptop-xps`, and `laptop-xps-2in1`.
7. Explicitly exclude `bmrc-hpc`.
8. Keep Kubuntu's PipeWire, WirePlumber, Bluetooth and system audio stack distro-owned. Do not install a second audio server or make system-level Bluetooth changes.

## Repository findings

- `AGENTS.md` assigns PipeWire and system services to Kubuntu. Nix/Home Manager owns user-space state and declarative user configuration. This feature must configure the existing distro audio stack rather than install or replace it.
- `flake.nix` builds three desktop Home Manager configurations from `home/common.nix` and per-host modules. The `bmrc-hpc` composition is independent and must not acquire desktop audio packages, services or configuration.
- `home/common.nix` imports `home/desktop/default.nix`. That module is the shared desktop integration point and already imports explicit feature modules such as `vicinae.nix` and `klipper-auto-paste.nix`.
- There is no existing audio, PipeWire, WirePlumber or headphone-profile module in the repository. There are no existing headphone enrollment utilities.
- `scripts/check` runs `scripts/check-static`, `nix flake check --no-update-lock-file`, lock-file immutability checks and `git diff --check`. `scripts/check-static` contains focused regression tests and repository formatting/lint checks. `scripts/check-kubuntu` is a read-only host checker and can be extended with appropriate runtime/configuration checks.
- The repository uses a committed `flake.lock`; routine feature implementation must not refresh unrelated inputs or update the lock without a demonstrated dependency requirement.
- Root `PLAN.md` on `kubuntu` currently documents a separate desktop immediate-paste feature. This branch intentionally replaces that inherited plan with the current feature plan; do not alter the base branch's file.

## AutoEq measurement and profile provenance

Primary measurement:

- Repository: [jaakkopasanen/AutoEq](https://github.com/jaakkopasanen/AutoEq)
- Measurement: [oratory1990 — Anker Soundcore Space Q45 (ANC on)](https://github.com/jaakkopasanen/AutoEq/blob/master/measurements/oratory1990/data/over-ear/Anker%20Soundcore%20Space%20Q45%20%28ANC%20on%29.csv)
- Raw data URL: `measurements/oratory1990/data/over-ear/Anker Soundcore Space Q45 (ANC on).csv`
- The measurement is explicitly ANC-on and is the approved basis for this feature.

Important distinction:

- The measurement CSV is not itself a PipeWire filter-chain configuration or a ready-to-load parametric EQ profile.
- Existing generated Q45 presets from other measurement sources do not explicitly establish the ANC-on operating condition. Do not silently substitute Filk, Kuulokenurkka, Rtings, wired/passive or unspecified-mode presets.
- Generate the parametric EQ from the approved oratory1990 ANC-on measurement using AutoEq's documented workflow and record the exact target curve, generation settings, source revision and generated profile checksum.
- Do not invent filter coefficients or claim an EQ has been derived merely by copying the measurement CSV.
- Because bespoke online AutoEq discovery/fetch tooling is not approved, the enrollment helper should accept a manually downloaded/imported local profile. For the initial Q45 profile, generate/export the profile from the approved measurement as a deliberate preparation step and commit the validated resulting text profile plus provenance. Do not make network access a login/runtime dependency.
- Keep the AutoEq source attribution and any applicable license/provenance notices with the imported profile.

## Proposed architecture

### Shared Home Manager module

Proposed files (final names may be adjusted to fit the implementation):

```text
home/desktop/
  default.nix
  audio.nix
  headphones/
    default.nix
    devices.nix
    profiles/
      soundcore-q45/
        parametric-eq.conf
        README.md
scripts/
  enroll-headphones
scripts/
  test-headphone-enrollment.py
```

- Import one audio/headphone module from `home/desktop/default.nix`, which is already shared by all three desktop hosts.
- Keep per-device metadata, stable Bluetooth identity, profile reference and routing policy declarative.
- Keep EQ profile data as text assets in the repository, not mutable files downloaded during activation.
- Keep `bmrc-hpc` excluded through its existing separate composition; add an explicit flake assertion/regression test to prevent accidental desktop-module imports.
- Avoid per-host duplication unless actual host-specific hardware or runtime evidence requires it.

### PipeWire processing and virtual sink

- Inspect the exact PipeWire and WirePlumber versions shipped by the target Kubuntu release and verify supported configuration syntax before selecting the implementation.
- Prefer the distro's PipeWire filter-chain / parametric EQ facilities and a user-session declarative configuration mechanism compatible with Home Manager. Do not assume a NixOS-only PipeWire module is available on non-NixOS Kubuntu.
- Build a virtual EQ output sink with the imported parametric filter coefficients and the correct preamp/headroom. Preserve stereo channel mapping and a suitable sample-rate policy.
- Route the virtual sink to the Q45 Bluetooth audio endpoint, not to every audio output.
- Avoid creating a feedback loop in which the EQ sink is routed back into itself or into its own monitor.
- Ensure the EQ graph is inactive or harmless when the target Bluetooth endpoint is unavailable. Do not leave a stale default output that silently strands audio.
- Do not change global sample-rate, codec, Bluetooth profile or system audio policy without evidence and explicit scope.

### Automatic routing policy

Automatic routing is preferred but is a feasibility gate, not an assumption.

- Investigate WirePlumber's supported device/node matching and routing policy mechanisms for the installed version.
- Identify the Q45 using a stable Bluetooth device identity (for example, its Bluetooth address) and appropriate PipeWire/WirePlumber properties. Do not match only a localized display name if a stable identity is available.
- On connection, ensure the EQ chain is ready before moving the intended audio streams/default target to the EQ sink.
- On disconnect, restore a valid pre-existing/default output or allow the distro's normal policy to select the next available output. Do not hard-code a single unrelated fallback device.
- Preserve user ability to manually choose another output and avoid repeatedly overriding deliberate user selections.
- Test multiple connected outputs, reconnects, suspend/resume, profile changes and simultaneous audio streams.
- If the installed WirePlumber policy cannot implement this without fragile global policy overrides or an unmanaged daemon, implement a selectable virtual sink and document automatic routing as deferred. Do not add a custom always-running routing daemon solely to avoid this fallback without a clear justification.

### Enrollment helper

The helper is a repository maintenance tool, not a Bluetooth management tool.

Expected workflow:

1. Inspect already known/connected Bluetooth audio devices using available read-only tools; never initiate pairing, trust, connect, disconnect or remove operations.
2. Ask the user to select the target device and provide/confirm its stable identity and human-readable model name.
3. Ask for a local AutoEq parametric EQ profile file. Do not implement a bespoke web crawler, AutoEq database search service or runtime download mechanism.
4. Validate the imported profile format, filter count/types, numeric values, frequencies, Q values, gains, preamp and required metadata. Reject malformed, unsafe or ambiguous input rather than writing partial configuration.
5. Require explicit confirmation before adding or replacing a device registration.
6. Copy/import the profile into the declarative profile directory and record source measurement, source URL/revision where known, generation method/settings, profile checksum and ANC/mode notes.
7. Generate a deterministic declarative device entry, preserving existing entries and ordering. Make repeated enrollment idempotent and refuse duplicate stable identities.
8. Show a diff/summary and explain which repository files changed. The helper must not activate Home Manager, restart services, change system configuration or commit/push changes.
9. Provide a validation/dry-run mode and clear rollback instructions.

For the Q45, use the approved oratory1990 ANC-on measurement. The profile import should retain this explicit measurement provenance. The user manually obtains the generated profile through AutoEq's documented process; the helper only validates and registers it.

## Implementation work packages

1. **Version and runtime discovery**
   - Record target Kubuntu PipeWire, WirePlumber, BlueZ and relevant package versions.
   - Inspect installed configuration directories, user-session service behavior and available filter-chain modules.
   - Verify exact configuration syntax and lifecycle for the installed versions.
   - Determine whether Home Manager can declaratively install user configuration without claiming ownership of system services.

2. **Q45 profile preparation**
   - Generate a parametric EQ from the oratory1990 ANC-on measurement using the documented AutoEq workflow.
   - Record target curve, generation parameters, preamp, source revision and checksum.
   - Review the profile for correct units and supported filter types.
   - Preserve the source attribution and ANC-on assumption.

3. **Shared declarative audio module**
   - Add the shared audio/headphone module and Q45 profile.
   - Declare the EQ virtual sink and device-specific graph/routing configuration.
   - Ensure no duplicate audio server or global audio-stack replacement is introduced.
   - Keep the HPC composition unaffected.

4. **Automatic routing or safe manual fallback**
   - Prototype and validate the least invasive WirePlumber policy for Q45-specific routing.
   - Implement connect/disconnect handling and user override semantics if reliable.
   - Otherwise expose a selectable EQ sink and record automatic routing as a deferred limitation.

5. **Headphone enrollment utility**
   - Implement read-only device inspection and manual profile import.
   - Validate profiles and metadata.
   - Generate deterministic declarative registrations and profile assets.
   - Add unit tests for valid/invalid profiles, duplicate identities, idempotency, dry-run, overwrite confirmation and path handling.

6. **Regression tests and documentation**
   - Add static checks for module composition, profile provenance, device identity and HPC exclusion.
   - Add tests for generated PipeWire/WirePlumber configuration and routing invariants where practical.
   - Document enrollment, profile import, normal use, troubleshooting and rollback.
   - Extend `scripts/check-kubuntu` only with read-only checks that are meaningful on the target Kubuntu host.

## Verification and acceptance criteria

### Static and build validation

- `nix fmt -- --ci` or the repository's pinned `treefmt --ci` passes.
- `git diff --check` passes.
- `bash -n` and ShellCheck pass for the enrollment helper if implemented in Bash; Python syntax/lint/tests pass if Python is selected.
- `./scripts/check` passes, including all desktop Home Manager evaluations/builds and the HPC configuration.
- No unrelated `flake.lock` updates occur.
- Declarative assertions confirm the audio module is present on all three desktop hosts and absent from `bmrc-hpc`.
- Enrollment tests demonstrate idempotency and that the helper never invokes Bluetooth pairing or system-configuration mutation commands.

### Live Kubuntu acceptance

CI cannot certify real Bluetooth hardware, a live PipeWire graph or WirePlumber policy behavior. Validate on at least one real Kubuntu desktop, then confirm shared configuration evaluates on all three target hosts.

- Q45 pairs/connects using the user's existing Bluetooth setup; the feature does not pair it.
- The correct Q45 Bluetooth endpoint is identified reliably.
- ANC is manually enabled; the EQ profile is documented as based on the ANC-on measurement.
- The EQ virtual sink appears and audio passes through it without channel inversion, feedback or clipping at normal listening levels.
- The imported preamp/headroom is applied.
- Other audio outputs remain unaffected when the Q45 is not selected.
- Automatic connect/disconnect routing works reliably without defeating deliberate user routing; otherwise the manual sink fallback is accepted and documented.
- Reconnect, suspend/resume, multiple output devices and application stream movement behave correctly.
- Removing/disabling the EQ configuration restores ordinary distro routing.
- Enrollment of a second already-paired headphone works using a manually supplied local profile; no Bluetooth pairing or system-level changes occur.
- Repeat enrollment does not duplicate the device or profile.

## Risks and explicit non-goals

- **ANC state is external:** the EQ assumes ANC-on. Linux configuration does not toggle ANC or detect the physical ANC mode.
- **Measurement-to-profile gap:** the approved measurement needs AutoEq processing; the raw CSV cannot be used as a ready-made parametric filter profile.
- **WirePlumber version differences:** configuration formats and routing policy APIs vary by release. The implementation must target the installed Kubuntu version, not assume current upstream examples are compatible.
- **Automatic routing can conflict with user policy:** automatic routing must be device-specific, reversible and respectful of manual output selection. A manual sink is preferable to a fragile global policy override.
- **Bluetooth identity may vary:** use a stable device identity and handle renamed devices or duplicate model names.
- **No pairing or system Bluetooth management:** the helper will not pair, trust, connect, disconnect, remove devices, write BlueZ system configuration or install system packages.
- **No runtime profile fetching:** profile import is manual; login and activation must not depend on network availability.
- **No HPC audio integration:** `bmrc-hpc` remains a separate CLI-only composition.
- **No deployment authorization:** implementation, Home Manager activation on real hosts, service restarts and merge remain separate actions requiring subsequent authorization.

## Rollback

- Remove the shared audio module import or disable the headphone entry through declarative configuration.
- Remove the generated device registration and its profile asset, preserving unrelated headphone entries.
- Rebuild/activate a previous Home Manager generation or the reviewed configuration without the feature.
- Restore the normal output selection in the user session if needed.
- Do not purge PipeWire/WirePlumber state, alter BlueZ pairing databases or reset system audio configuration as part of rollback.

## Implementation record — 2026-12-31

- Implementation authorized by the owner; merge and deployment remain separate.
- Added shared desktop configuration, an empty declarative registry, a strict local profile enrollment helper, offline regression tests and a runbook. No lock or distro package changes.
- Candidate routing uses the upstream WirePlumber 0.5.13 smart filter policy and PipeWire parametric-equalizer module. It does not force the default output. Exact installed versions, graph lifecycle, and automatic routing safety remain unverified.
- Q45 registration is intentionally absent: actual A2DP node identity and an exported AutoEq oratory1990 ANC-on profile with provenance are required. Do not publish a real Bluetooth address without owner review.
- See docs/headphone-eq.md for the read-only discovery and enrollment steps. No activation, merge or live testing performed.

### Verification record

- PASS: Python compilation, offline enrollment regression suite and empty-registry validation executed in a temporary local copy. The two Python files' Git blob hashes matched the branch exactly (helper `11c8e8627e3f291563e5d35ffe68a8725897d6d0`, tests `ac4ccf5ed8b9c3be4ddfda21fffb60b273454eb8`). Tests use synthetic profiles/identities only.
- Added a flake check rendering a synthetic filter and asserting its address/profile match, stereo mapping and no fallback. Added a read-only activated-config check in scripts/check-kubuntu.
- NOT RUN locally: Nix formatter, full scripts/check and all host activation builds; the execution environment has no Nix and cannot clone the repository. Push-triggered GitHub Actions checks are the remaining static/build gate.
- BLOCKED: initial Q45 profile generation/import and device registration require the approved AutoEq export and real A2DP discovery. No actual Bluetooth identity or generated coefficients have been committed. Live acceptance and any manual fallback decision remain pending.
