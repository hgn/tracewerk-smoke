# Tracewerk Software Factory

Central design and operating guide for the **Tracewerk** agentic software factory: simple structures, physical isolation, zero rot, clear visibility, and long-term autonomous operation.

## 1. Repository Layout and Container Isolation

![Repository layout and Rootless Podman container isolation](assets/repo-and-isolation.png)

All artifacts live in **one GitHub repository** (`hgn/tracewerk`, SHA-256), split into **6 top-level folders on `main`** and one isolated **orphan branch `holdout/main`**:

```text
tracewerk/                          # Branch: main
├── AGENTS.md                       # <= 80 lines: entry point, precedence, commands
├── README.md                       # <= 50 lines: human overview
├── .agents/                        # Standard: agentskills.io + Antigravity
│   ├── rules/                      # 4 always-on base rules (<= 50 lines/file)
│   ├── roles/                      # 11 role cards (YAML mounts + skills, <= 40 lines)
│   └── skills/<name>/SKILL.md      # 21 progressive skills (<= 150 lines) + schema.json
├── .github/                        # Control plane: issue forms, CODEOWNERS, 5 CI workflows
├── specs/                          # Single read-only contract (HLR, reqs, glossary, spec, ADRs, lock)
├── factory/                        # Deterministic engine (Python / uv), containers, config, registries
├── product/                        # App code + unit tests (writable for implementer; empty until sign-off)
└── tests/component/                # Independent component tests (read-only for implementer, executable)

Branch holdout/main                 # Orphan branch with zero shared Git history
├── manifest.yaml                   # test_id -> req_ids (at least 30% HLR-only)
└── tests/                          # Locked E2E acceptance tests (mounted at Exit Gate only)
```

### Why This Layout
- **No `docs/` graveyard and no log bloat in Git:** ADRs live in `specs/adr/` inside the single read-only contract. Telemetry and release snapshots go to GitHub Actions and Release Artifacts.
- **Single source of truth for config:** Active model tiers, adapters, and cross-family `distinct_pairs` live solely in [`factory/config/roles.toml`](config/roles.toml). Role mounts and skill assignments live solely in [`.agents/roles/`](../.agents/roles/). Product build/test commands live in [`factory/config/product.toml`](config/product.toml). Execution and line limits live in [`factory/config/budgets.toml`](config/budgets.toml).
- **Physical isolation in one repo:** Only the host orchestrator (`factory`) holds `.git` and `GH_TOKEN`. Every Rootless Podman container runs hardened (`--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`) on a `.git`-free snapshot with strict `:ro` and `:rw` mounts. Hidden paths do not exist inside the container.
- **Honest network boundary:** Verification containers run with `--network=none`. Agent containers currently run with `network: unrestricted` so CLI tools can reach LLM APIs (egress allowlist proxy is deferred until after Baseline 1).

## 2. Roles, Model Independence, and Interactions

![Factory roles, model independence, gates, and feedback loops](assets/roles-and-loops.png)

Hard rule: **Author != Verifier != Merger**, and **builder model family != verifier and test-author model family** (enforced by `factory validate` from `factory/config/roles.toml`). Model Family A builds specs, plans, and product code (`agy`); Model Family B independently audits specs, authors blind tests, and reviews PRs (`claude`). Concrete model IDs and effort tiers are configured solely in [`factory/config/roles.toml`](config/roles.toml).

> [!NOTE]
> **Who writes the product code?** Only **one** role ever writes application code and unit tests in `product/`: **`implementer`**. All other 10 agent roles are read-only or blind toward `product/`.

### How Roles Hand Off Work (No Shared Chat, No Polling)

![Inner ticket loop handoff across trigger, host orchestrator, ephemeral Podman containers, and GitHub outcomes](assets/inner-loop-handoff.png)

Agents **never talk directly to each other** and never poll GitHub in a background loop:
- **Trigger (push or manual, zero polling):** Run `factory ticket --issue <nr>` locally, or attach the GitHub label `run:agent` (or trigger `dispatch.yml` in `ticket` mode) to dispatch to your self-hosted Podman runner.
- **Gate 2 (`Ticket Gate`):** Before any slice runs, the host verifies `specs/baseline.lock.json` (SHA-256 intact) and confirms `## Open Questions` is empty.
- **Host-mediated handoffs (`planner` -> `implementer` -> `reviewer`):** Each role runs in its own ephemeral container (with `pytest` and `ruff` preinstalled in `/opt/tools/bin`) and returns JSON validated directly against its skill `schema.json`. On `changes_requested`, the host loops findings to a fresh `implementer` container up to `max_iterations_per_ticket` or `max_runtime_seconds_per_run`, halting early after 3 structurally identical findings (`(rule_or_req, location)`). Provider quota errors pause with exit code `3`; expired OAuth sessions pause with exit code `4` without burning strikes or setting `gate:halt`.

### Role Responsibilities and Mount Matrix

Exact skill lists live in each role card under `.agents/roles/`.

#### Human Operator
Owns product intent, settles design trade-offs, resolves spec conflicts, and signs off high-leverage gates (`specs/hlr.yaml`, Gate 1 freeze, Gate 4 release, `gate:halt` escalations).

#### Coordinator, Gates, and Second-Line CI (`factory` CLI + GitHub Actions, No AI)
Stages `.git`-free workspaces, runs hardened Podman containers, verifies diffs and schemas, locks baselines with SHA-256, runs all CI workflows, enforces structured 3-strikes HALT and budgets, posts the PR Execution Journal, and manages auto-merge.

#### Specifier ([`specifier.md`](../.agents/roles/specifier.md), Model Family A)
Interviews the human branch-by-branch in one continuous context, then authors `specs/glossary.yaml`, `specs/adr/`, `specs/requirements.yaml`, and `specs/spec.md`.
- **Mounts:** `specs/hlr.yaml`, `specs/baseline.lock.json` (`:ro`); `specs/glossary.yaml`, `specs/adr/`, `specs/requirements.yaml`, `specs/spec.md` (`:rw`); `product/`, `tests/component/`, `holdout/` (hidden).

#### Spec Auditor ([`spec-auditor.md`](../.agents/roles/spec-auditor.md), Model Family B)
Audits `specs/hlr.yaml` before grilling and cross-checks all `specs/` files before Gate 1 freeze without silently resolving conflicts.
- **Mounts:** `specs/` (`:ro`); `product/`, `tests/component/`, `holdout/` (hidden).

#### Ticket Slicer ([`ticket-slicer.md`](../.agents/roles/ticket-slicer.md), Model Family A)
Breaks a frozen baseline into small, vertical, independently testable GitHub tickets starting with an end-to-end tracer bullet and an acyclic `depends_on` DAG.
- **Mounts:** `specs/` (`:ro`); `product/`, `tests/component/`, `holdout/` (hidden).

#### Planner ([`planner.md`](../.agents/roles/planner.md), Model Family A)
Compacts relevant codebase paths and invariants from `product/`, then emits a minimal, file-exact test-first plan (`plan-ticket/schema.json`) in a fresh context.
- **Mounts:** `specs/`, `product/`, `tests/component/` (`:ro`); `holdout/` (hidden).

#### Implementer ([`implementer.md`](../.agents/roles/implementer.md), Model Family A)
Delivers one vertical slice inside `product/` using ticket-level test-first discipline, systematic root-cause debugging on failure, and fresh verification before handoff.
- **Mounts:** `specs/`, `tests/component/` (`:ro`); `product/` (`:rw`); `holdout/`, `.git` (hidden).

> [!TIP]
> **Language and domain skills:** Once Baseline 1 ADRs pick the product tech stack and domain formats (for example, Go, Rust, TypeScript, UI, or ReqIF), populate `factory/config/product.toml` and add dedicated skills under `.agents/skills/` referenced from `.agents/roles/implementer.md` and `reviewer.md`.

#### PR Reviewer ([`reviewer.md`](../.agents/roles/reviewer.md), Model Family B)
Independently gates every pull request with a two-stage review (Stage 1 spec compliance, Stage 2 code and test quality) and emits structured findings (`review-pr/schema.json`).
- **Mounts:** `specs/`, `product/`, `tests/component/` (`:ro`); `holdout/` (hidden).

#### Component Test Author ([`component-test-author.md`](../.agents/roles/component-test-author.md), Model Family B)
Builds independent black-box component tests in `tests/component/` solely from `specs/`, tagged with exact `REQ-IDs`.
- **Mounts:** `specs/` (`:ro`); `tests/component/` (`:rw`); `product/`, `holdout/` (hidden).

#### Holdout Test Author ([`holdout-test-author.md`](../.agents/roles/holdout-test-author.md), Model Family B)
Builds locked end-to-end acceptance tests on orphan branch `holdout/main` (at least 30% derived strictly from `specs/hlr.yaml`) and maintains `holdout/manifest.yaml`.
- **Mounts:** `specs/` (`:ro`); `holdout/` (`:rw`); `product/`, `tests/component/` (hidden).

#### Defect Analyst ([`defect-analyst.md`](../.agents/roles/defect-analyst.md), Model Family B)
Triages incoming defects, classifies the root escape cause, updates registries, requires a product regression test, and proposes a shared factory guard only on a proven process or harness gap.
- **Mounts:** `specs/`, `product/`, `tests/component/`, `factory/` (`:ro`); `factory/registry/` (`:rw`); `holdout/` (hidden).

#### Role Auditor ([`role-auditor.md`](../.agents/roles/role-auditor.md), Model Family B)
Prevents silent architectural, test, operational, and governance rot by emitting at most 5 prioritized decisions and auditing surviving mutation-test mutants.
- **Mounts:** `specs/`, `product/`, `tests/component/`, `factory/`, `.agents/` (`:ro`); `holdout/` (hidden).

#### Exploratory QA ([`exploratory-qa.md`](../.agents/roles/exploratory-qa.md), Model Family A, Optional)
Exercises built release candidates strictly as an external end user without reading source code, reporting reproducible defects and usability gaps.
- **Mounts:** `specs/hlr.yaml`, `specs/spec.md`, built artifact (`:ro`); `product/`, `tests/component/`, `holdout/` (hidden).

## 3. Skill Catalog and Automatic Activation

- **Interactive (`agy`):** Discovers `.agents/skills/*/SKILL.md` automatically via progressive disclosure (`name` + `description`).
- **Isolated runs (`factory run` / `factory ticket`):** The host stages only the skills assigned in `.agents/roles/<role>.md`, passes the skill `schema.json` to the CLI, and validates the parsed output directly against that same `schema.json` (single source of truth).
- **Zero dead skills:** `factory validate` rejects any role without skills, any orphan skill, and any invalid `schema.json`.

| Skill | Origin | Goal | Role(s) | Contract |
| --- | --- | --- | --- | --- |
| [`review-hlr`](../.agents/skills/review-hlr/SKILL.md) | [Spec Gate / Osmani](https://addyosmani.com/blog/software-factories/) | Audit HLR wording for conflicts, gaps, and missing non-goals | `spec-auditor` | [`schema.json`](../.agents/skills/review-hlr/schema.json) |
| [`grill-me`](../.agents/skills/grill-me/SKILL.md) | [Matt Pocock](https://github.com/mattpocock/skills) | Interview human branch-by-branch across all 9 design topics | `specifier` | prose |
| [`write-adr`](../.agents/skills/write-adr/SKILL.md) | [MADR](https://adr.github.io/madr/) | Record settled architecture choices as immutable ADRs (<= 60 lines) | `specifier` | markdown |
| [`derive-requirements`](../.agents/skills/derive-requirements/SKILL.md) | [Spec-Driven Dev](https://github.com/github/spec-kit) | Derive atomic `REQ-NNNN` linked to `HLR` `parent_id` | `specifier` | YAML |
| [`write-spec`](../.agents/skills/write-spec/SKILL.md) | [Matt Pocock](https://github.com/mattpocock/skills) | Maintain concise `specs/spec.md` linking all `REQ-NNNN` and seams | `specifier` | markdown |
| [`consistency-check`](../.agents/skills/consistency-check/SKILL.md) | [Osmani / 2nd Model](https://addyosmani.com/blog/software-factories/) | Cross-check all `specs/` files with zero self-resolution | `spec-auditor` | [`schema.json`](../.agents/skills/consistency-check/schema.json) |
| [`slice-tickets`](../.agents/skills/slice-tickets/SKILL.md) | [Matt Pocock](https://github.com/mattpocock/skills) | Cut frozen specs into vertical tracer-bullet slices with acyclic DAG | `ticket-slicer` | [`schema.json`](../.agents/skills/slice-tickets/schema.json) |
| [`research-codebase`](../.agents/skills/research-codebase/SKILL.md) | [Dex Horthy (RPI 1)](https://ai.engineer/talks/context-engineering-for-complex-codebases) | Compact relevant codebase paths, flows, and invariants before planning | `planner` | [`schema.json`](../.agents/skills/research-codebase/schema.json) |
| [`plan-ticket`](../.agents/skills/plan-ticket/SKILL.md) | [Horthy](https://ai.engineer/talks/context-engineering-for-complex-codebases) / [Superpowers](https://github.com/obra/superpowers) | Emit file-exact `red` tests, edits inside `allowed_paths`, verify cmds | `planner` | [`schema.json`](../.agents/skills/plan-ticket/schema.json) |
| [`implement-ticket`](../.agents/skills/implement-ticket/SKILL.md) | [Pocock](https://github.com/mattpocock/skills) / [Fowler](https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html) | Execute ticket-level test-first (red -> green -> refactor) in `product/` | `implementer` | [`schema.json`](../.agents/skills/implement-ticket/schema.json) |
| [`systematic-debugging`](../.agents/skills/systematic-debugging/SKILL.md) | [Superpowers](https://github.com/obra/superpowers) | Enforce 4-phase root-cause diagnosis on unexpected failure | `implementer` | process |
| [`verification-before-completion`](../.agents/skills/verification-before-completion/SKILL.md) | [Superpowers](https://github.com/obra/superpowers) | Require fresh command output after final edit before handoff | `implementer`, test authors | process |
| [`review-pr`](../.agents/skills/review-pr/SKILL.md) | [Superpowers](https://github.com/obra/superpowers) | Run 2-stage second-model review (spec compliance + code quality) | `reviewer` | [`schema.json`](../.agents/skills/review-pr/schema.json) |
| [`write-component-tests`](../.agents/skills/write-component-tests/SKILL.md) | [StrongDM](https://factory.strongdm.ai/) | Author blind black-box component tests in `tests/component/` | `component-test-author` | tests |
| [`write-holdout-tests`](../.agents/skills/write-holdout-tests/SKILL.md) | [StrongDM](https://factory.strongdm.ai/) | Author locked E2E acceptance tests on `holdout/main` (>= 30% HLR-only) | `holdout-test-author` | manifest + tests |
| [`exploratory-qa`](../.agents/skills/exploratory-qa/SKILL.md) | [StrongDM / External QA](https://factory.strongdm.ai/) | Exercise release candidates as an external end user | `exploratory-qa` | reports |
| [`triage-defect`](../.agents/skills/triage-defect/SKILL.md) | [Anthropic Harness](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | Classify reports into `duplicate`, `user-error`, `bugfix`, `req-change` | `defect-analyst` | [`schema.json`](../.agents/skills/triage-defect/schema.json) |
| [`escape-analysis`](../.agents/skills/escape-analysis/SKILL.md) | [Osmani / Targeted Double Fix](https://addyosmani.com/blog/software-factories/) | Classify escape cause, require product test, guard shared gaps only | `defect-analyst` | registry |
| [`mutation-audit`](../.agents/skills/mutation-audit/SKILL.md) | [Meta Mutation Testing](https://arxiv.org/abs/2501.12862) | Separate real test gaps from equivalent mutants | `role-auditor` | [`schema.json`](../.agents/skills/mutation-audit/schema.json) |
| [`role-audit`](../.agents/skills/role-audit/SKILL.md) | [Osmani / Multi-Role](https://addyosmani.com/blog/software-factories/) | Emit max 5 prioritized decisions across 5 health perspectives | `role-auditor` | [`schema.json`](../.agents/skills/role-audit/schema.json) |
| [`rule-hygiene`](../.agents/skills/rule-hygiene/SKILL.md) | [Harness Engineering](https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html) | Convert prose rules into code validators and prune duplicates | `defect-analyst`, `role-auditor` | process |

## 4. Why Every Role Runs in a Container (and Alternatives)

Running `implementer` and tests in containers is obvious. Putting read-only roles like `planner` and `reviewer` in containers as well is a deliberate trade-off:
1. **Kernel-enforced read-only, never prompt trust:** CLI agents carry shell and edit tools. Kernel `:ro` mounts plus `--read-only` root FS make any accidental write fail physically with `EROFS`.
2. **Hard holdout and secret invisibility:** Even a read-only agent on the host sits next to `.git` (containing `holdout/main` refs), `GH_TOKEN`, and `~/.ssh`. A `.git`-free, token-free container blocks read-leaks into Plan JSON or PR comments.
3. **Zero session bleed across tickets:** Ephemeral containers (`--rm`, `--tmpfs /tmp`) prevent temp files or caches from bleeding between tickets.
4. **One uniform execution path:** Every role uses the same `stage_workspace -> podman run -> destroy` code in `factory/src/factory/podman.py`.

| Alternative | How It Works | Pros | Trade-Offs |
| --- | --- | --- | --- |
| **Rootless Podman for all roles** *(current)* | Every role runs in a `--read-only --cap-drop=ALL` container on a `.git`-free snapshot | Strongest local/CI parity; zero `.git`/secret/holdout leaks; uniform runner; kernel `EROFS` | Requires Podman + two small Containerfiles; ~0.5 to 1.5 s startup per step |
| **1. Bubblewrap (`bwrap`)** | Linux mount namespaces without container images | Instant startup (~10 ms); true kernel mount isolation | Linux-only; inherits host libraries instead of a pinned OS image |
| **2. Selective containers (writers only)** | Containers for writers/Exit Gate; read-only roles on host | Slightly faster for planning and review | Relies on CLI flags instead of kernel `EROFS`; two runner code paths |
| **3. MicroVMs (Firecracker / Kata)** | Separate Linux kernel per run | Defends even against kernel exploits | Heavy host setup for a single-machine factory |
| **4. Plain Git worktrees + CI guards** | Host worktrees; `pr-gate.yml` checks diffs afterward | Zero sandbox setup | Cannot prevent read-leaks (`holdout/main`, `~/.ssh`) or destructive commands |

## 5. Visibility, Mission Control, and Central KPIs

Every human operator should see in 3 seconds where the project stands, what is done, what is blocked, and what single command comes next, with zero running servers and zero log bloat in Git:

| View | Command | What It Shows |
| --- | --- | --- |
| **Terminal compass** | `uv run --directory factory factory status` | Current phase (1 to 5), slice progress bar, HLR/REQ/ticket status, KPI summary, and the single next recommended command |
| **GitHub Mission Control** | `uv run --directory factory factory status --sync-github` | One pinned GitHub issue (`[DASHBOARD] Factory Mission Control`) updated in-place with a colored Mermaid traceability graph (`HLR -> REQ -> Slice / PR`), ticket table, and KPIs |
| **Local HTML Mission Control** | `uv run --directory factory factory dashboard --open` | Self-contained single-file HTML dashboard (`~/.local/share/tracewerk-factory/dashboards/`) with 5-phase stepper, KPI cards, Kanban board, and traceability matrix |
| **Central KPI report** | `uv run --directory factory factory kpi` | First-pass yield, HALT rate, average duration, token usage, and tracked cost aggregated from `~/.local/share/tracewerk-factory/metrics/<repo>.jsonl` |

![Local HTML Mission Control dashboard showing next action, 5-phase stepper, KPI cards, slice Kanban board, and requirements traceability](assets/mission-control-dashboard.png)

Every pull request opened by `factory ticket` also updates its PR body **in-place** (no repetitive comment spam) with a status alert banner, 4-column KPI bar, pipeline timeline, changed files, and collapsible full step notes:

![In-place Pull Request Run Summary showing approval alert, KPI summary bar, pipeline timeline, and changed files](assets/pr-run-summary.png)

## 6. How to Get Started (Empty Factory to First Release)

Follow these 9 steps in order when `specs/` and `product/` are empty. Never skip Gate 1 or `factory selftest`.

### Quick Checklist (Once the Bare-Metal Factory Is Ready)
1. **5-minute one-time setup:** Run `factory auth-agy` and `factory auth-claude` (isolated OAuth homes with automatic refresh-token persistence), create GitHub Milestone `baseline-1`, and enable branch protection on `main` + environment `release-approval`.
2. **Start small (Baseline 1):** Collect 5 to 10 rough bullet notes (core problem, first user flow, platform, non-goals). Start a fresh interactive session with `/grill-me` to turn them into 4 to 6 crisp `HLR-0001`..`HLR-0006` entries, then review and commit `specs/hlr.yaml`.
3. **Run the full loop (Steps 4 to 8):** `spec-auditor` (`review-hlr`) -> `factory grill` (`specifier`, populating `specs/` and `factory/config/product.toml`) -> `consistency-check` -> `factory gate entry` -> `ticket-slicer` + `create-issues` + blind tests -> `factory ticket --issue 1 --no-auto-merge` and inspect `factory status` and the PR Run Summary.

> [!TIP]
> **Recommended Dry Run Before Your Real Product:** Before authoring real product specs, run a tiny 2-HLR throwaway CLI (for example, a 2-ticket `slugify` tool) end-to-end through the factory to catch host, auth, or container issues early. Use a disposable GitHub repo (`<repo>-smoke`) or a temporary local branch with `--no-github` instead of `git reset --hard` on `main` so your real repo stays clean and starts at Issue `#1`. Cherry-pick any factory fixes back to `main`, then delete the smoke repo or branch.

### Step 1: Verify Host and Build Container Images
```bash
uv sync --directory factory
uv run --directory factory factory doctor
uv run --directory factory factory selftest
podman build -t localhost/tracewerk-agent:latest -f factory/containers/Containerfile.agent factory
podman build -t localhost/tracewerk-verify:latest -f factory/containers/Containerfile.verify factory
uv run --directory factory factory auth-agy      # one-time OAuth login into isolated agy keyring
uv run --directory factory factory auth-claude   # one-time OAuth login into isolated claude home
```

### Step 2: Configure GitHub Control Plane
```bash
uv run --directory factory factory init-github
```
On GitHub: enable branch protection on `main` (require `pr-gate.yml` and `ci.yml`, allow auto-merge), create the `release-approval` environment with yourself as required reviewer, and create Milestone `baseline-1`.

### Step 3: Write High-Level Requirements (`specs/hlr.yaml`)
Edit `specs/hlr.yaml` by hand with durable `HLR-0001`, `HLR-0002`, ... entries, or co-author interactively:
```bash
agy -i "Help me draft specs/hlr.yaml using /grill-me. Interview me one question at a time about goals, target users, core capabilities, platforms, and non-goals for Tracewerk. Only write specs/hlr.yaml after I confirm."
```
> [!IMPORTANT]
> **Human ownership rule:** You must review and commit the final `specs/hlr.yaml`. No automated role ever gets write access to it.

### Step 4: Audit HLR Before Grilling
```bash
uv run --directory factory factory run spec-auditor --skill review-hlr \
  --prompt "Audit specs/hlr.yaml and emit clarification findings."
```

### Step 5: Grill and Produce Baseline 1 Specs (`specifier`)
Calling `/grill-me` without a kickoff prompt does not tell the agent which files to read or write. Use the built-in command (launches `specifier` with the full kickoff prompt and model from `roles.toml`):
```bash
uv run --directory factory factory grill
```
*(Use `factory grill --dry-run` to inspect the exact command.)*

### Step 6: Second-Model Consistency Check and Gate 1 Freeze
```bash
uv run --directory factory factory run spec-auditor --skill consistency-check \
  --prompt "Cross-check all files in specs/ before Baseline 1 freeze."
uv run --directory factory factory gate entry --baseline baseline-1
uv run --directory factory factory gate ticket
```
Commit `specs/baseline.lock.json` and push to `main`.

### Step 7: Slice Vertical Tickets and Write Blind Tests in Parallel
Vertical slicing keeps each ticket inside the model's smart window; blind tests written before product code prove the tests check the contract rather than mirroring code bugs:
```bash
uv run --directory factory factory run ticket-slicer --skill slice-tickets \
  --prompt "Slice frozen specs/ into vertical tracer-bullet tickets." > /tmp/slices.json
uv run --directory factory factory create-issues --from /tmp/slices.json --milestone baseline-1
uv run --directory factory factory run component-test-author --skill write-component-tests \
  --prompt "Write black-box component tests for all component-level REQ-IDs in specs/."
uv run --directory factory factory run holdout-test-author --skill write-holdout-tests \
  --prompt "Write locked E2E acceptance tests (>= 30% HLR-only) and update manifest.yaml."
```
Commit `tests/component/` to `main` and push both `main` and `holdout/main`.

### Step 8: Run the Inner Ticket Loop (Build Product Code)
Each ticket runs in three separate fresh containers (`planner` -> `implementer` -> `reviewer`), updates the PR body **in-place** with a compact **Factory Run Summary** (status alert, KPI bar, timeline, changed files; zero logs in Git), records central KPIs, syncs the pinned Mission Control issue, and enables auto-merge on approval:
```bash
uv run --directory factory factory ticket --issue 1 --dry-run
uv run --directory factory factory ticket --issue 1 --no-auto-merge   # recommended for first 5 slices
uv run --directory factory factory ticket --issue 1                   # enables GitHub auto-merge
```
*(Recommended: inspect the first 5 slices manually with `--no-auto-merge` and spot-check later architectural boundary changes before relying on auto-merge.)*

### Step 9: Exit Gate and Human Release (Gate 3 and Gate 4)
Trigger `.github/workflows/release.yml` (`workflow_dispatch`) with `milestone: baseline-1` and `release_tag: v0.1.0`. GitHub runs Exit Gate (`--network=none`), uploads the evidence bundle, pauses at `release-approval` for your sign-off, and publishes the GitHub Release.

## 7. Day-to-Day Operations

> [!IMPORTANT]
> **Where a Human Can Intervene Directly (Not Only via `hlr.yaml`)**
> - **Product goal or scope change:** Edit `specs/hlr.yaml` -> `specifier` -> `consistency-check` -> freeze `baseline-N+1`.
> - **Architecture decision (ADR) without changing HLR:** Add `specs/adr/NNNN-*.md` (or supersede via `supersedes: ADR-MMMM`; never edit accepted ADRs) -> update affected `specs/` -> `consistency-check` -> freeze `baseline-N+1`.
> - **Factory, test-floor, or model-routing change** (`factory/`, `.agents/`, `roles.toml`, `product.toml`, `ratchet.json`): Edit directly on `main` via PR; no new product baseline is needed.

### Key Loops
- **New requirement or ADR:** Update `specs/`, run `spec-auditor` (`consistency-check`), freeze `baseline-N+1` (`factory gate entry`), slice delta tickets, and run `factory ticket`.
- **Raise quality floors:** Add blind tests (`component-test-author` / `holdout-test-author`), audit mutation survivors (`role-auditor`), or raise numeric floors via `factory ratchet update --metrics-json '...'`.
- **Defect loop (targeted double fix):** File `.github/ISSUE_TEMPLATE/defect.yml` -> `defect-analyst` (`triage-defect`) -> bugfix slice with product regression test (`REQ-ID`) -> `escape-analysis`. Update `error-classes.yaml` and `experiments.yaml`; change shared factory rules only when analysis proves a shared process or harness gap (otherwise record `factory-fix: not-applicable`).
- **HALT vs Pause:** Spec conflicts, 3 identical structured findings, budget exhaustion, or runtime errors label `gate:halt` with the full journal attached (exit code `2`). Provider quota errors pause cleanly with exit code `3`, and expired OAuth sessions pause with exit code `4` (re-run `factory auth-agy` or `factory auth-claude`) without setting `gate:halt` or burning strikes.
- **Triggering runs:** Local CLI (`factory ticket` / `factory run`), GitHub push (`run:agent` label or `dispatch.yml` in `ticket` or `run` mode), and automated no-AI checks (`pr-gate.yml`, `ci.yml`, `nightly.yml` at 03:00 UTC).

## 8. Core Principles and Anti-Rot Summary

- **Agent = Model + Harness:** Quality comes from deterministic guards (validators, container mounts, schemas, ratchet), not long prose prompts.
- **Conflict means HALT:** Precedence is `specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan.
- **Day-1 anti-rot checks:** Hard line caps on every core doc (including `factory/README.md`), hyphenated filenames in factory paths, lossless PNG assets, zero em-dashes, ratchet floors, targeted double-fix escape analysis, and `factory selftest` (8/8 live verification).
