# PLAN.md — KDE Connect and host-specific Wi-Fi hotspot

## Status and scope

- Base branch: `kubuntu`
- Base commit: `29b6adf9736203056c319f933f9cf514d242fba3`
- Feature branch: `feat/kde-connect-hotspot`
- Owner approved the requirements and creation of this branch and plan on 2026-12-28.
- Implementation, merge and live deployment are not authorized by this approval.
- Replace the inherited root plan on this feature branch only. Preserve the previous plan and history on kubuntu.

## Approved requirements

| Host | KDE Connect | Hotspot activation | Supported modes |
| --- | --- | --- | --- |
| workstation-orcrb | Enabled | Automatic at graphical session startup | Local-only and internet sharing |
| laptop-xps | Enabled | Manual | Local-only and internet sharing |
| laptop-xps-2in1 | Enabled | Manual | Local-only and internet sharing |
| bmrc-hpc | Excluded | Excluded | Neither |

- Enable native KDE Connect for communication with paired devices even when the upstream Wi-Fi isolates clients, by connecting the peer to a host-provided access point.
- Preserve the host's existing Wi-Fi connection while hosting the access point. Never silently disconnect it, replace its default route, or switch to AP-only mode.
- Prefer 5 GHz where hardware, upstream channel, regulatory domain and peer compatibility permit. A documented 2.4 GHz fallback is acceptable if it preserves upstream connectivity.
- Separate SSID and strong password for each host; never commit plaintext credentials.
- Prefer native Plasma networking controls, with a guarded launcher/shortcut if native controls cannot enforce the safety requirements. CLI diagnostics are secondary.
- Support both local-only and explicitly selected internet-sharing modes. Local-only is the proposed safe default, including automatic startup; no automatic internet forwarding unless separately configured and approved.
- Keep normal KDE Connect pairing and user-controlled plugin preferences. Preserve existing desktop and networking behaviour.

## Repository findings

- [AGENTS.md](AGENTS.md) and [docs/architecture.md](docs/architecture.md) assign NetworkManager, system services, KDE applications, Plasma, Qt and KF6 to Kubuntu 26.04 LTS. Ansible verifies the baseline and provisions minimal host extras; Home Manager owns user preferences and user services. Do not install a Nix KDE Connect or NetworkManager runtime, change Netplan's renderer, introduce another desktop runtime or extend the sole Panel Colorizer native QML exception.
- [ansible/site.yml](ansible/site.yml) verifies NetworkManager.service is enabled in its read-only baseline play. Its later provisioning tasks already use community.general.nmcli for Home-WiFi and Work-WiFi, with vault-backed WPA-PSK, autoconnect, Home-WiFi priority 10, no_log and diff suppression. It also provisions AnyConnect and Tailscale. Preserve these profiles, credentials, routing and VPN policies.
- [ansible/inventory/hosts.yml](ansible/inventory/hosts.yml) contains all three desktop hosts and their system capabilities. Use it as the authoritative source for system-side hotspot host policy. [home/hosts](home/hosts) and [home/desktop/default.nix](home/desktop/default.nix) provide host overrides and shared desktop composition. Avoid duplicated divergent host policy; if a session unit needs a Nix-side switch, validate consistency across both layers or consume a nonsecret provisioned policy.
- [flake.nix](flake.nix) composes the three desktops through home/common.nix; bmrc-hpc is a separate rootless composition. No graphical or privileged dependencies may reach it.
- [home/desktop/klipper-auto-paste.nix](home/desktop/klipper-auto-paste.nix) demonstrates a graphical-session-bound user service. Its Plasma target and ordering are a reference, not a reason to modify that service. [home/desktop/startup.nix](home/desktop/startup.nix) is a narrowly scoped compatibility module; do not extend its environment injection.
- [scripts/apply](scripts/apply) performs preflight, Ansible, pinned Home Manager activation and read-only postflight. Check mode does not activate Home Manager. Full apply is required for new system provisioning; home-only cannot provision packages or AP profiles.
- [scripts/check-static](scripts/check-static), [scripts/check](scripts/check), [scripts/check-kubuntu](scripts/check-kubuntu) and the disposable Kubuntu integration inventory provide the existing validation framework. The checker rejects Nix KDE binaries and D-Bus activation services; extend checks narrowly as appropriate.
- No dedicated KDE Connect or hotspot implementation was found in the inspected tree/search. Existing on-host installation, firewall configuration, wireless capabilities and upstream network policy are not established by repository inspection.

## Phase 1 — Mandatory feasibility investigation

Do not implement speculative hardware assumptions. Collect read-only evidence on each real host (or request it from the owner) before enabling AP activation. Record sanitized outputs, not real SSIDs, MACs, credentials or institutional identifiers in public Git.

- Check Kubuntu package candidates and installed versions for kdeconnect, NetworkManager, iw and any strictly necessary DHCP/firewall components. Inspect package-owned executables, D-Bus activation and Plasma integration; verify native KDE Connect startup and avoid duplicate daemon instances. Inspect the installed NetworkManager and community.general.nmcli capabilities and upstream documentation for the exact version. Check existing firewall manager (UFW, nftables or other), forwarding, VPN routes and policy.
- Inspect `nmcli device status`, `iw dev`, `iw list` (or per-phy info), `iw reg get`, `rfkill list` and active connection/default-route state. Verify AP mode, valid interface combinations allowing simultaneous managed + AP, maximum interfaces and channels, permitted 5 GHz channels, no-IR/DFS restrictions, firmware/driver constraints and whether the device can create a separately managed AP virtual interface. A driver advertising AP support alone is insufficient.
- Establish whether workstation-orcrb has an independent AP-capable adapter, wired upstream, or a single concurrent-capable radio. Do not infer this from its GPU profile. Verify both laptop adapters separately. With single-channel concurrency, the AP may have to use the upstream channel; a 2.4 GHz upstream can preclude a 5 GHz AP. Never override the regulatory domain, force a channel switch or disconnect the upstream to meet the band preference.
- Prefer a dedicated AP-capable radio when available. Otherwise validate simultaneous managed/AP virtual interfaces under NetworkManager, including lifecycle, suspend/resume and roaming. Do not use an unguarded `nmcli device wifi hotspot` on the active station interface: it may replace the station connection. If concurrency cannot be proven, leave the hotspot inactive and report the hardware blocker; propose a second adapter only with owner approval.
- Confirm native KDE Connect discovery and pairing on the AP subnet and verify the version's required TCP/UDP port range (commonly 1714–1764). Confirm mobile platform compatibility, discovery broadcasts and optional manual IP entry. Do not assume a successful association implies KDE Connect reachability.
- Verify that the upstream network permits personal access points and, separately, internet sharing. Do not circumvent institutional restrictions, captive portals, VPN policies or managed firewall rules. Local-only operation must remain independent of upstream reachability.

Record the exact verified APIs and chosen implementation before coding. If the owner cannot provide real-host evidence, implement only safely testable scaffolding with activation fail-closed and mark hardware acceptance pending; do not claim feature completion.

## Phase 2 — Native KDE Connect provisioning

- Add a narrowly scoped distro APT task in the system extras portion of ansible/site.yml or a dedicated imported task file (proposed ansible/tasks/kde-connect-hotspot.yml). Verify the package name and dependencies against Resolute before adding it. Keep the baseline play verification-only; do not make preflight require a package that a first full apply has yet to install.
- Use packaged daemon, System Settings, tray integration and native activation mechanism. No second service or Nix Qt/KF runtime. If native Plasma configuration is necessary, add a focused home/desktop/kde-connect.nix module with verified preference keys only; do not manage writable pairing state, certificates, device IDs or plugin secrets declaratively.
- Preserve existing paired devices and clipboard privacy settings, including the guarded Klipper/Emojier and Vicinae integrations. No automatic pairing, blanket plugin enablement or new clipboard watchers. Verify remote clipboard behaviour does not trigger unintended paste.
- Extend postflight/runtime ownership checks to verify distro package ownership and absence of Nix KDE Connect binaries if appropriate. Keep preflight and postflight read-only.

## Phase 3 — Host policy and secure NetworkManager profiles

- Define validated host-scoped policy in ansible/inventory/hosts.yml (proposed hotspot activation enum automatic/manual/disabled; default mode local-only; preferred band 5 GHz; optional explicit AP interface selector). Use explicit host entries and reject invalid values. Ensure CI inventory uses safe disposable values and never starts a physical hotspot.
- Provision distinct stable profile IDs for local-only and sharing modes per host, bound to the verified AP interface, with mutually exclusive activation and autoconnect disabled. Use one stable host-specific SSID (proposed KDE-Connect-<hostname>) and password per host across its two modes unless a verified native UI constraint requires a different naming convention. Never expose passwords through profile names, logs, diffs, command arguments, environment dumps or Nix derivations.
- Verify the exact NetworkManager keyfile/nmcli or supported Ansible module settings before selecting implementation. Prefer native idempotent profile provisioning; use narrowly scoped, root-owned 0600 NetworkManager keyfiles or a supported secret-safe interface if the module cannot represent AP mode and security. Do not overwrite unrelated profiles or restart NetworkManager. Use a scoped reload only when necessary and verify it preserves the station connection.
- Respect AGENTS.md and docs/vault.md: Bitwarden is the authority for new application credentials, with encrypted legacy Ansible Vault permitted for explicitly scoped network provisioning. Determine whether new hotspot PSKs should be retrieved from Bitwarden at provisioning time or stored in the existing encrypted network Vault; do not expand the legacy exception without owner confirmation if required. Generate separate strong random PSKs using a secure runtime method if absent; persist only in the approved secret authority and NetworkManager's protected local storage. Never rotate on routine apply. Suppress sensitive task output and diffs, including check mode. Use synthetic CI credentials, never production secrets. Document retrieval, rotation and recovery without printing passwords.
- Use WPA2-Personal with AES/CCMP at minimum; prefer WPA3-SAE or a compatible transition mode only if the installed AP implementation and peer devices support it. No open, WEP or TKIP fallback. Verify actual negotiated security and regulatory-compliant band selection.
- Allocate a dedicated non-overlapping IPv4 subnet per host; verify against active upstream, VPN, Tailscale and local routes. Use a stable gateway and DHCP for peer addressing, without changing the host's upstream default route. Choose and document actual subnet values after checking collisions. IPv6 must either have equivalent local-only/forwarding protections or be disabled on the AP profile; do not change upstream IPv6.
- Local-only: supply local addressing and DHCP without forwarding, NAT, DNS proxy to upstream or an advertised internet path where feasible. Do not assume ipv4.method=shared is local-only: NetworkManager's shared mode normally provides NAT/forwarding. Verify whether native settings can implement local-only; otherwise use a narrowly scoped AP-only DHCP/forwarding policy integrated with the existing firewall. Do not introduce a global DHCP server or conflicting DNS listener. Prove no routed internet, VPN or other LAN access from the peer, including IPv6.
- Sharing: use verified NetworkManager shared mode or equivalent native capability with forwarding/NAT limited to the AP subnet and approved upstream egress. Verify DNS, route selection and VPN interaction. Do not expose corporate/VPN/Tailscale subnets or bridge isolated upstream clients; if safe egress cannot be constrained, fail closed. Do not globally enable forwarding or flush firewall tables as a shortcut.
- Apply only necessary interface/subnet-scoped firewall permissions for DHCP, DNS where required, and KDE Connect TCP/UDP ports. Preserve ordinary trusted-LAN KDE Connect operation without opening those ports globally on untrusted interfaces. Restrict peer access to other host services and other networks; assess AP client isolation separately from host-to-peer connectivity. Use existing firewall ownership and avoid competing managers or blanket UFW changes.

## Phase 4 — Activation and native desktop controls

- Implement a single guarded lifecycle path for start(local-only/shared), stop and status. Prefer NetworkManager's native interfaces; use a small auditable helper only for verified gaps (capability checks, AP interface lifecycle, safe mode switching). No second networking daemon, custom GUI or polling for client isolation.
- Pre-start checks: policy enabled, NetworkManager ready, AP interface identified and managed, radio unblocked, valid concurrency/channel, no subnet conflict, protected profile present, safe firewall policy, existing upstream preserved. Capture nonsecret upstream connection/interface and default route before activation. Refuse unsupported or ambiguous conditions with actionable diagnostics; do not fall back to disrupting Wi-Fi.
- If a virtual interface is required, create and remove only the feature-owned interface, with a narrowly scoped system-side mechanism and verified permissions. Do not grant blanket sudo, broad polkit authorization or use setuid helpers. Prefer existing NetworkManager authorization for active local users. If privileged operations are unavoidable, document the exact minimal authorization boundary and seek approval before introducing it.
- After activation verify the original station connection and routes remain intact, AP is on the expected interface, and correct firewall/mode state is active. If activation partially fails or upstream is lost, tear down only the feature AP and its owned rules/interface, preserve station profiles and report failure. Serialize concurrent start/stop/mode-switch requests; make operations idempotent and bounded. Avoid repeated retries or restart storms.
- Automatic host: start the selected default mode at graphical session startup on workstation-orcrb only, via a verified graphical-session-bound user unit or equivalent native session mechanism. Respect NetworkManager readiness, active local session and manual stop; stop the automatically managed AP on session termination, unless owner explicitly requests persistence. Handle logout, reboot, suspend/resume and upstream roaming without surprise reactivation or route loss. Do not start before login or during Ansible convergence.
- Manual hosts: provision profiles but never activate at boot, login, apply or resume without user action. Prefer the Plasma network applet if it can safely activate the correct interface and enforce guards. If direct native activation can bypass safety, expose clearly named native desktop launchers (start local-only, start sharing, stop, status) or optional non-conflicting shortcuts invoking the guarded path. Verify Plasma/KRunner discovery and notification behaviour. Do not bind a new global shortcut without checking existing assignments and obtaining approval for the chosen key.
- Mode switching must stop only the current feature AP, transition firewall and addressing safely, and start the selected mode; a brief peer reconnect is acceptable, upstream disruption is not. If transition fails, leave the AP stopped or restore a verified safe local-only state, never unintended sharing.
- On all hosts retain native KDE Connect device discovery, pairing, reconnection and file transfer. Document joining the hotspot from the peer, handling mobile no-internet warnings, and selecting the host IP manually if discovery fails. Do not require disabling the peer's mobile data or security controls globally.

## Phase 5 — Documentation and regression tests

Proposed files (final names depend on feasibility; avoid unnecessary abstraction):
- ansible/inventory/hosts.yml and .github/kubuntu-integration-inventory.yml: host policy and safe CI fixtures.
- ansible/site.yml and a focused ansible/tasks/ task file, templates or files only as needed: package, profiles and system-side policy.
- home/desktop/default.nix and a focused desktop module, plus host overrides only if necessary: native session integration and controls.
- scripts/test-kde-connect-hotspot.py (or equivalent existing test pattern), scripts/check-static, scripts/check-kubuntu and relevant runtime ownership checks.
- README.md, docs/architecture.md, docs/validation.md, docs/vault.md and a focused runbook if necessary: operation, prerequisites, secret handling, diagnostics and rollback.
- No unrelated flake.lock changes, stateVersion changes, KDE runtime paths, TLP changes, NAS activation, existing VPN/Wi-Fi modifications or HPC changes.

Add tests for policy matrix, invalid policy, missing/unsupported adapter, station/AP interface separation, channel constraints, 5 GHz fallback, blocked radio, missing credentials, subnet conflict, no upstream, route loss, firewall failure, repeated start/stop, mode switching, logout, check-mode no mutation, secret redaction and exclusion of HPC. Use command stubs or isolated network namespaces where suitable; do not manipulate real Wi-Fi in CI. Verify first-run check mode works without installed optional packages or real AP hardware and repeated provisioning converges.

## Validation

### Static, build and integration

- Inspect verified upstream interfaces and exact package versions; record evidence and any unverified assumptions.
- Run nix fmt (or nix fmt -- --ci for verification), git diff --check and ./scripts/check, which runs static checks in the pinned dev shell and nix flake check without updating the lock. Build all host activation packages, including HPC, and verify the latter has no new graphical/network dependencies.
- Run existing Ansible syntax/lint/inventory checks and targeted regression tests through scripts/check-static. Exercise check-mode and convergence using disposable CI inventory/credentials. Do not start a real AP in generic CI; VM success is not proof of physical wireless concurrency.
- Inspect final diff, confirm only intended files changed, confirm no plaintext secrets in Git or Nix store, and report all checks not run.

### Live acceptance — separately authorized

Use real Kubuntu hosts with a fallback local login and recovery path. Record actual hardware, driver, NetworkManager, KDE Connect and Plasma versions, regulatory/channel evidence and sanitized results. Verify institutional permission for testing. Run full apply check/diff first, then full apply only after deployment approval. Test on all three desktop hosts, not just one.

| Scenario | Acceptance criterion |
| --- | --- |
| Fresh login on workstation-orcrb | One guarded local-only AP starts if supported; original Wi-Fi and route remain usable |
| Boot/login/apply on both laptops | No AP starts automatically; native control available |
| Manual start/stop on all hosts | Correct profile/interface, no duplicate AP, no upstream interruption |
| 5 GHz supported / unavailable | Prefer valid 5 GHz; safe 2.4 GHz fallback or clear refusal, no forced channel changes |
| Single radio lacks concurrency / radio blocked | AP remains off, station remains connected, useful diagnostic |
| Client-isolated upstream Wi-Fi | Peer cannot reach host via upstream but can discover/pair over feature AP and exchange test files |
| Local-only mode | DHCP and KDE Connect work; no upstream internet, VPN/LAN forwarding or unintended IPv6 path |
| Sharing mode | Peer gets internet only via approved egress; protected host/network services remain inaccessible |
| Mode switch / repeated activation | Correct mode and firewall, no unintended forwarding, upstream preserved |
| Upstream roaming/loss, suspend/resume | Safe teardown or verified recovery; no station takeover or unrequested manual-host activation |
| Logout/login and reboot | Automatic policy respected; manual stop and session lifecycle documented and tested |
| Firewall enabled and VPN/Tailscale active | No broad ingress or unauthorized forwarding; existing network behaviour preserved |
| Existing trusted LAN and KDE Connect pairing | Existing device identity, pairings and normal operation preserved |
| Repeat apply and check mode | Convergent provisioning, no credentials exposed, no unexpected AP activation |
| HPC | No package, service, desktop or inventory change |

A successful pairing on ordinary Wi-Fi does not satisfy the client-isolation acceptance gate. Physical tests and network-policy approval remain mandatory; mark any unrun scenarios unverified.

## Rollback and recovery

- Stop only the feature-owned AP via its native control/guarded helper. Verify station connectivity and original routes; reconnect the existing station profile through native Plasma controls if necessary.
- Disable automatic session activation, remove only feature-owned profiles, virtual interface and firewall rules, and reload only affected configuration without restarting the whole networking stack. Preserve existing Home-WiFi, Work-WiFi, VPN, Tailscale and user-created connections.
- Revert the feature commit(s) and restore the previous Home Manager generation; explicitly undo system-side artifacts because Home Manager rollback alone does not reverse Ansible provisioning. Do not automatically purge distro KDE Connect or delete pairing certificates/configuration; package removal and secret deletion are separate explicit decisions.
- Document recovery from a partial provisioning or activation failure, including how to identify the owned profile IDs and units without displaying credentials.

## Open feasibility gates and decisions

- Actual workstation upstream medium and all three adapters' concurrent AP/station support are unknown. No live hardware, package, firewall, regulatory or network policy checks were executed during planning.
- Local-only as the default, per-host SSID naming, 2.4 GHz fallback, stopping automatic AP at logout and profile-based mode selection are proposed design defaults, not independently verified capabilities. Confirm any required deviation before implementation.
- Confirm the precise approved secret authority for new hotspot credentials if the existing encrypted network Vault exception does not cover them. Do not request plaintext credentials in Git or chat.
- If native NetworkManager/Plasma cannot safely satisfy concurrency, local-only isolation, or guarded activation, report the exact blocker and propose the smallest compatible alternative for owner approval. Do not silently weaken the requirements.
- Implementation, PR creation/merge and live deployment require separate explicit authorization.
