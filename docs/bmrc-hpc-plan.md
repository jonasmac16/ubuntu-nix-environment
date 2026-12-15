> Historical planning record, superseded by [the deployment runbook](bmrc-hpc.md).
> Proposed requirements and unverified gates below are not current implementation claims.

# PLAN.md — Rootless BMRC HPC Home Manager Host

## 1. Goal and execution authority

Add a fourth logical Home Manager host, `bmrc-hpc`, for an unprivileged SSH user on the University of Oxford BMRC HPC cluster. Provide a reproducible, Nix-first scientific CLI environment, Bash and Zsh integration, and a Catppuccin-themed HPC-aware Starship prompt. Preserve the three existing Kubuntu hosts.

**Execution instruction for the future implementation agent:** Read `AGENTS.md`, inspect the current repository and pinned upstream sources, then execute this plan on a dedicated feature branch using authorised GitHub and execution tools. Create commits and a pull request, but do not merge or deploy to BMRC without separate owner approval. Report checks not executed. This document is a plan, not evidence of implementation or successful validation.

- Repository: https://github.com/jonasmac16/ubuntu-nix-environment
- Base branch: `kubuntu`
- Investigated baseline: `bf2af5efee08ef5567efeba9af5ed9bde75f8549`
- Proposed implementation branch: `feat/bmrc-hpc-host`
- Existing hosts: `workstation-orcrb`, `laptop-xps`, `laptop-xps-2in1`
- New logical host: `bmrc-hpc` (not a physical hostname)
- Owner-approved decisions: rootless Nix; deployment-derived identity with explicit overrides; Bash default, Zsh optional; Nix-first user tools; minimum 100-second automated Nextflow scheduler polling; replace the previous root-level plan.

## 2. Mandatory constraints

1. No sudo, APT, Ansible, system services, system configuration changes, login-shell changes, or graphical environment on BMRC. Do not add BMRC to either Ansible inventory.
2. Do not bypass cluster security restrictions or assume user namespaces, PRoot, FUSE, network access, or writable `/nix` are permitted. Obtain policy confirmation before using a rootless backend. Fail closed if none is viable.
3. Preserve cluster-native Slurm, Apptainer/Singularity, Environment Modules, GPU drivers, and site MPI where required. Do not shadow their binaries or inject incompatible global library paths.
4. Keep the committed lock file unchanged during normal deployment. Any dependency changes require explicit justification and separate review. Preserve existing `home.stateVersion = "26.11"`; verify suitability for the new profile against pinned Home Manager.
5. Never force-replace existing BMRC startup files. Preserve site initialization and user data, make backups before activation, and document restoration. Never commit credentials, tokens, research data or private local identity files; never put secrets in the Nix store.
6. No automatic scheduler queries in prompts or shell startup. Automated scheduler queries by Nextflow must respect a minimum 100-second interval, including concurrent polling mechanisms where applicable; verify actual behavior against site policy.
7. Do not run intensive builds, workflows, recursive scans or stress tests on login nodes. Use approved build/cache infrastructure or allocations as appropriate.
8. Keep the existing workstation apply, bootstrap, update, desktop and Ansible behavior unchanged. Prefer small coherent modules and native Home Manager options.
9. No live cluster tests, job submissions, data transfers or physical deployment without separate permission. CI must not claim real cluster acceptance.

## 3. Repository findings and architecture

`flake.nix` currently uses one `homeFor` constructor for three x86_64-linux hosts, importing Plasma Manager, Spicetify and `home/common.nix`. Its checks build each host and evaluate four theme flavours. `home/common.nix` hard-codes `jonas` and `/home/jonas`, imports desktop and applications, enables fontconfig and generic Linux integration, forces Bash startup files and removes Kubuntu onboarding links. `home/shell/zsh.nix` uses system Zsh (`package = null`) and a daemon-specific Nix startup path. `home/shell/starship.nix` already supports Bash/Zsh and shared Catppuccin colours. `home/desktop/theme.nix` defines a pure flavour option; the palette is in `home/desktop/catppuccin-palette.nix`. `home/terminal/` contains reusable CLI modules but also workstation-oriented packages. `home/applications/workflows.nix` installs Nextflow; the workstation Apptainer runtime is installed by Ansible. `scripts/apply`, `bootstrap` and `update` are Kubuntu-specific. The existing deployment tests enforce those boundaries.

Create a portable base and a separate headless composition. Keep desktop imports, font packages, forced Bash files and onboarding cleanup in the Kubuntu composition. Reuse the existing palette and flavour option without importing graphical modules. Keep existing theme option compatibility. Do not import the research profile wholesale. Disable unnecessary generic Linux GPU integration and avoid desktop/session services in HPC. Use a deterministic CI identity and an explicit deployment-local identity input, rather than unrestricted impure evaluation. Verify the actual mechanism against pinned Nix and Home Manager; do not assume a flake output can accept arbitrary runtime arguments.

### Candidate file map

| Path | Change |
|---|---|
| `flake.nix` | Separate desktop and HPC composition; register fourth output, checks and theme matrix |
| `home/base.nix` | Portable foundation |
| `home/common.nix` | Retain workstation-specific composition and behavior |
| `home/hosts/bmrc-hpc.nix` | Headless host and identity options |
| `home/profiles/hpc.nix` | Selected CLI modules |
| `home/hpc/{default,environment,packages,slurm,nextflow,datalad,storage}.nix` | Candidate HPC modules; consolidate where appropriate |
| `home/shell/{zsh,starship,starship-hpc}.nix` | Portable initialization and HPC-only prompt |
| `home/terminal/` | Reuse or split CLI modules; add selected themes |
| `scripts/{bootstrap-hpc,apply-hpc,check-hpc,update-hpc}` | Independent unprivileged deployment |
| `scripts/test-hpc-config.py` | HPC regression tests |
| `scripts/check-static`, `scripts/check`, cache publication scripts | Include applicable HPC checks; audit host assumptions |
| `.github/workflows/` | Audit build/cache matrices; keep Kubuntu integration inventory desktop-only |
| `README.md`, `AGENTS.md`, `docs/{architecture,application-modules,validation,bmrc-hpc}.md` | Document new ownership and runbook |

Names are proposals; minimise unnecessary abstractions. Inspect `scripts/check-home-config.py` and runtime ownership checks before reuse: desktop-specific positive assertions must not be applied to HPC.

## 4. Phase 1 — Baseline and upstream verification

Fetch the current base, record SHA, inspect open PRs for overlap, create the feature branch, and run baseline `./scripts/check` where authorised. Record pre-existing failures. Verify pinned versions and package attributes from `flake.lock`, not latest documentation alone. Inspect both CI workflows, cache publication scripts and all hard-coded host lists. Do not modify the lock merely to simplify implementation.

Consult official sources:

- BMRC: https://www.medsci.ox.ac.uk/divisional-services/support-services-1/bmrc and https://bmrc.ox.ac.uk/ (locate current user, storage, software module, Slurm and login-node policies; confirm URLs and requirements).
- Nix: https://nix.dev/manual/nix/ ; Home Manager: https://github.com/nix-community/home-manager
- Rootless candidate: https://github.com/DavHau/nix-portable
- Starship: https://starship.rs/config/ ; Slurm: https://slurm.schedmd.com/sbatch.html and https://slurm.schedmd.com/squeue.html
- Nextflow: https://www.nextflow.io/docs/latest/ ; nf-core: https://nf-co.re/docs
- DataLad: https://handbook.datalad.org/ ; Git-annex: https://git-annex.branchable.com/
- Apptainer: https://apptainer.org/docs/ ; Environment Modules: https://modules.readthedocs.io/
- Catppuccin: https://catppuccin.com/ports/ and https://github.com/catppuccin

Record exact versions, source revisions, verified options, policy evidence and unresolved questions in the runbook. Do not treat public documentation as proof of account-specific permissions.

## 5. Phase 2 — Rootless runtime and storage feasibility gate

Check whether a usable administrator-provided Nix already exists. Otherwise evaluate a pinned, integrity-verified nix-portable release, permitted namespace-based alternatives, and PRoot only if explicitly permitted. Do not use a conventional installer that assumes writable `/nix` or requires root. Do not execute unverified downloaded installers. Validate architecture, kernel and backend requirements, shared filesystem locking, symlinks, executable mounts, permissions, store database integrity and cache trust. Use the repository's public cache only with verified signing keys and supported configuration; never require upload credentials on BMRC.

**Critical gate:** A successful rootless `nix build` is insufficient. Home Manager activation, generated scripts and their `/nix/store` shebangs, shell integrations and application execution must work through a supported runtime context. Determine whether ordinary SSH shells, tmux and Slurm jobs need a wrapper or explicit environment entry; document that interface. Verify visibility of the store on compute nodes and safe concurrent access. Do not promise transparent execution outside the namespace if unsupported. If no policy-compliant mechanism satisfies these requirements, stop deployment work and report the blocker; headless flake and offline tests may still be developed.

Derive username with `id -un`, home from validated `$HOME`/account metadata, architecture from `uname -m`, group and work directory from explicit overrides or validated site paths. Do not infer research group from primary Unix group without verification. Treat `/users/<group>/<username>` and `/well/<group>/users/<username>` as candidate site conventions, not universal facts. Verify writable, private directories and quotas. Reject root, unsafe paths, missing identity, ambiguous group and mismatched account/home. Provide explicit overrides and a non-secret local configuration format with deterministic evaluation and a CI fixture. Explain which local values enter generated store paths.

Keep essential dotfiles and credentials in home. Place the rootless store and large tool-specific caches in approved persistent group storage only after compatibility and quota checks. Respect site-provided TMPDIR for job-local temporary files; never place persistent state there. Configure Nextflow assets, work directories and container caches explicitly; keep project work and DataLad annex content project-owned. Avoid global XDG relocation unless compatibility is verified. No automatic migration, recursive deletion or garbage collection of research data. Document storage footprint, quota checks, retention and safe cleanup.

## 6. Phase 3 — Headless profile and package selection

Use Nix-first for user-space tools, but prefer site-native infrastructure. Verify package attributes, availability, closure size, licence and runtime compatibility at the pinned revision. Include Nextflow with compatible Java, DataLad and Git-annex as core requirements; add nf-core CLI if viable. Reuse Git, Atuin, Fzf, Zoxide, Eza, fd, ripgrep, Micro, Yazi, TLDR and suitable transfer tools. Evaluate bat, delta, Git LFS, tmux, btop, procs, duf, dua, jq, yq, Miller, csvkit, rsync, rclone, curl, wget, zstd, pigz, unzip, Python, uv, direnv, tree and terminal Markdown tools. Include only justified packages; report omissions and reasons. Avoid browsh/browser dependencies, desktop launchers, hardware utilities, stress-ng, speed tests and unnecessary workstation packages. Do not start Pueue or other background services by default. Monitoring tools must be used within site policy; local job queues are not a substitute for Slurm.

Preserve system Bash and Zsh executables. Bash remains the account default; configure optional interactive Zsh without chsh or automatic exec. Audit site startup files and source ordering. Preserve Environment Modules, SSH noninteractive commands, SCP/SFTP, batch scripts, PATH precedence for cluster tools, and existing user settings. Keep startup silent in noninteractive shells. Do not globally load scientific modules, change TERM or force truecolor on unsupported clients. Provide a safe first-activation backup and restore procedure; use a tested fallback SSH session.

## 7. Phase 4 — HPC Starship and CLI theming

Retain existing workstation prompt unchanged. Extend the HPC format only, using pinned Starship native modules and lightweight custom modules. Prefer environment variables and bounded local metadata detection. Always show SSH hostname and distinguish an active allocation from an unallocated session; label LOGIN only with verified node identification, otherwise use neutral SSH/unallocated context. Do not infer allocation solely from hostname.

| Context | Detection and display |
|---|---|
| Slurm | `SLURM_JOB_ID`, job name, partition, array task, account/QoS if present |
| CPU/memory/GPU | Display available allocation variables with correct units and scope; distinguish CPUs per task from tasks, memory per node from per CPU; omit unknown values |
| Nextflow | Local `nextflow.config`, `.nf` or verified project markers; profile only from explicitly supplied context, never infer active execution from a file |
| DataLad | Bounded local `.datalad` metadata and Git-annex repository markers; handle worktrees/subdatasets safely; no status scans |
| Environment Modules | `LOADEDMODULES`, compact count or truncated list |
| Environments | Conda, Python venv, Nix shell, Apptainer context when reliably detected |
| Git | Branch and bounded status; disable expensive status by default on HPC if needed, especially annex datasets |

Never run `squeue`, `sacct`, `scontrol`, Nextflow/Java, DataLad status, git-annex status, recursive scans or network requests during prompt rendering. Provide explicitly invoked status helpers if useful; no background polling or auto-refresh. Sanitize/truncate displayed values, handle missing commands and unset variables, and test shell quoting and Starship format escaping. Target warm prompt latency under 100 ms in a representative local fixture and measure actual shared-filesystem latency separately; do not claim a guarantee on BMRC. Provide ASCII/no-Nerd-Font fallback and reasonable narrow-terminal behavior.

Reuse Catppuccin Mocha and Peach accents, preserve Latte, Frappe and Macchiato selection. Apply palette to Starship, Fzf, Atuin, Micro, Git, Yazi, Eza and verified Bat, delta, tmux, btop and shell highlighting integrations. Prefer official ports and native options; pin any new theme assets. Keep semantic error/success colours. Do not install remote terminal emulators or fonts solely for SSH; document local client requirements.

## 8. Phase 5 — Nextflow, Slurm and DataLad

Create an opt-in BMRC Nextflow execution profile or documented include, not a forced global executor. Verify the pinned Nextflow configuration syntax and precedence, including Slurm executor queue polling, status polling, submission rate and any other scheduler queries. Set applicable automated polling intervals to at least 100 seconds and verify effective configuration and aggregate query behavior; if the runtime cannot comply, report the limitation and do not certify the profile. Do not invent unsupported option names. Preserve project overrides but document that overrides must comply with BMRC policy. Keep partition, account, QoS, resource requests and walltime configurable. Use site-native Slurm and Apptainer; verify module initialization, Java runtime, container execution, cache paths and job environment inheritance. Provide project-specific work directory, resume, trace/report/timeline examples and conservative submission limits. Run the Nextflow controller only in a site-approved context. Do not submit a real job without permission.

Install DataLad and Git-annex through pinned Nix packages if viable. Verify Git interoperability, SSH remotes, annex filesystem behavior, dataset detection and small synthetic dataset operations. Keep credentials and remote configuration user-owned. Never automatically initialise datasets, fetch annex content, sync remotes, transfer research data or modify existing repositories. Provide explicit examples using disposable datasets only. Do not force annex backend or shared-repository settings globally without evidence.

## 9. Phase 6 — Deployment interface

Proposed commands (implement and verify before documenting as supported):

```sh
./scripts/bootstrap-hpc
./scripts/check-hpc
./scripts/apply-hpc
./scripts/update-hpc
```

Bootstrap checks policy/runtime prerequisites and identity, provisions only the approved user-space runtime with pinned verified assets, and is idempotent. Check performs read-only preflight and appropriate evaluation/build checks; distinguish build-only from activation dry-run. Apply explicitly selects `bmrc-hpc`, validates identity and runtime, checks dotfile conflicts, builds from committed pins, then activates only after successful preflight and backup. Abort at every failed stage. Update requires a clean checkout and fast-forward-only update, delegates once to HPC apply, and never updates flake.lock implicitly. Do not use physical hostname equality as a profile guard; use validated account and explicit profile selection. Existing desktop scripts should reject HPC rather than accidentally provisioning it. Provide rollback via the previous Home Manager generation within the same rootless runtime, plus manual restoration of backed-up startup files. Explain that rollback does not revert repository changes or research data.

## 10. Phase 7 — Validation and CI

Run the strongest available checks, inspect the final diff and report exact outcomes. Suggested commands, subject to verified implementation:

```sh
./scripts/check
nix flake check --no-update-lock-file
nix build --no-update-lock-file --no-link .#homeConfigurations.bmrc-hpc.activationPackage
nix fmt -- --ci
git diff --check
```

Use the deterministic CI identity for the build above. Add tests to the existing static harness, ShellCheck/shfmt/Bash syntax checks and pinned Nix formatter. Test Zsh syntax with an appropriate interpreter. Audit cache publication for all four activation roots without publishing deployment-specific identity or private data. Keep desktop runtime checks and Ansible inventory tests scoped to the three workstations. Add strict negative checks for HPC desktop packages, Plasma configuration, graphical autostart, privileged operations and scheduler/runtime shadowing. Compare existing host generated settings and package selections against baseline; investigate unintended differences.

| Test | Required evidence |
|---|---|
| Four host outputs and four flavours each | CI evaluation/build; alternate flavours may be evaluation-only as existing convention |
| Workstation regression | Existing static, deployment, ownership and Ansible checks |
| HPC deployment orchestration | Stub commands; assert no sudo/APT/Ansible/systemctl, no activation after failure, lock unchanged, identity overrides and backup behavior |
| Shell behavior | Bash/Zsh interactive and noninteractive fixtures; site initialization preserved, no unsolicited output |
| Prompt | Simulated Slurm variables, arrays, missing values, Nextflow/DataLad fixtures, ASCII mode, narrow widths, command stubs rejecting scheduler/network calls, latency measurements |
| Scientific tools | Pinned package builds, version checks, effective Nextflow profile parsing, disposable DataLad fixture |
| Rootless runtime | Approved backend test; activation, ordinary shell and job-context executable visibility, rollback |
| Real BMRC acceptance | Separate authorised session: quota, shared store, module precedence, SSH, small approved Slurm/Nextflow/Apptainer tests, repeat activation and rollback |

Never report a check as passed unless actually executed. Record CI logs and distinguish static, simulated, local runtime and real cluster evidence. If the environment lacks shell execution, use authorised GitHub Actions and report unavailable tests.

## 11. Phase 8 — Documentation and delivery

Update README supported hosts and deployment table; clearly separate workstation and BMRC commands. Amend AGENTS.md ownership rules to describe the headless exception without weakening desktop boundaries. Document architecture, application selections, theme coverage, identity overrides, storage and cache policy, rootless runtime entry, site modules, Slurm helpers, Nextflow profile usage, DataLad safety, SSH startup recovery, troubleshooting and rollback in `docs/bmrc-hpc.md`. Update validation documentation with evidence and limitations. Review final diff for secrets, unrelated changes, accidental lock updates and privileged commands. Commit coherent changes on the feature branch and open a PR with summary, tests, remaining blockers and manual acceptance checklist. Do not merge or deploy.

## 12. Definition of done and unresolved gates

The fourth headless configuration builds with deterministic inputs; the existing three hosts retain behavior; rootless deployment is fail-closed and documented; Bash/Zsh and CLI theming work; the prompt is informative without scheduler polling; Nextflow and DataLad integrate safely; storage and identity are configurable; CI and documentation cover the new profile. Actual BMRC readiness additionally requires verified policy permission, compatible shared storage, rootless executable visibility across nodes, successful activation/rollback, and site-compliant scientific runtime tests. These remain unverified at plan creation. If a gate fails, report the specific blocker and safe alternatives rather than claiming full deployment support.