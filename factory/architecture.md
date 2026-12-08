# Factory Architecture

Design and operating guide for the **Tracewerk** agentic software factory: simple structures, physical isolation, zero rot, and long-term autonomous operation.

## 1. Repository Layout and Container Isolation

![Repository layout and Rootless Podman container isolation](assets/repo-and-isolation.png)

All artifacts live in **one GitHub repository** (`hgn/tracewerk`, SHA-256), split into **6 top-level folders on `main`** and one isolated **orphan branch `holdout/main`**:

```text
tracewerk/                          # Branch: main
├── AGENTS.md                       # <= 80 lines: entry point, precedence, commands
├── README.md                       # <= 50 lines: human overview
├── .agents/                        # Standard: agentskills.io + Antigravity
│   ├── rules/                      # 4 always-on base rules (<= 50 lines/file)
│   ├── roles/                      # 11 role cards (YAML mounts + <= 40 lines)
│   └── skills/<name>/SKILL.md      # 21 progressive skills (<= 150 lines) + schema.json
├── .github/                        # Control plane: issue forms, CODEOWNERS, 5 CI workflows
├── specs/                          # Single :ro contract (HLR, reqs, glossary, spec, ADRs, lock)
├── factory/                        # Deterministic engine (Python / uv), containers, config, registries
├── product/                        # App code + unit tests (implementer :rw; empty until sign-off)
└── tests/component/                # Independent component tests (implementer :ro, executable)

Branch holdout/main                 # Orphan branch with zero shared Git history
├── manifest.yaml                   # test_id -> req_ids (at least 30% HLR-only)
└── tests/                          # Locked E2E acceptance tests (mounted at Exit Gate only)
```

### Why This Layout
- **No `docs/` graveyard and no log bloat in Git:** ADRs live in `specs/adr/` inside the single `:ro` contract. Telemetry and release snapshots go to GitHub Actions and Release Artifacts.
- **Structured YAML/JSON over prose:** `hlr.yaml`, `requirements.yaml`, `glossary.yaml`, `roles.toml`, `budgets.toml`, and `ratchet.json` are short and 100% machine-validated.
- **Physical isolation in one repo:** Only the host orchestrator (`factory`) holds `.git` and `GH_TOKEN`. Every Rootless Podman container runs hardened (`--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`) on a `.git`-free snapshot with strict `:ro` and `:rw` mounts. Hidden paths do not exist inside the container.

## 2. Roles, Model Independence, and Interactions

![Factory roles, model independence, gates, and feedback loops](assets/roles-and-loops.png)

Hard rule: **Author != Verifier != Merger**, and **builder model family != verifier and test-author model family** (enforced by `factory validate` from `factory/config/roles.toml`). `AgentAdapter` lets you switch any role to `claude` or `codex` in `factory/config/roles.toml` with zero code changes.

### Human Operator
- **Filled by:** Human (single operator today; boundaries scale to a team).
- **Goal:** Own product intent, resolve conflicts, and sign off high-leverage gates.
- **What it does:** Writes `specs/hlr.yaml`, answers grilling questions, signs Gate 1 (baseline freeze) and Gate 4 (release), and resolves `gate:halt` or `type:clarification` escalations.
- **Skills used:** None (human judgment).
- **Boundaries:** Full access to all branches, `CODEOWNERS` paths, and GitHub environment approvals.

### Coordinator, Gates, and Second-Line CI
- **Filled by:** Deterministic software (`factory` Python CLI + GitHub Actions, zero AI).
- **Goal:** Guarantee repeatability, isolation, path guards, and metric floors without trusting any LLM.
- **What it does:** Stages `.git`-free workspaces, launches hardened Podman containers, verifies diffs against `mount_rw`, locks baselines with SHA-256, runs `pr-gate.yml`, `ci.yml`, `nightly.yml`, and `release.yml`, enforces 3-strikes HALT, and triggers auto-merge.
- **Skills used:** None (pure deterministic code).
- **Boundaries:** Sole holder of `.git` and `GH_TOKEN` on host and CI.

### `specifier`
- **Filled by:** Agent (`agy` / Gemini 4, Model Family A).
- **Goal:** Turn high-level human intent into a complete, unambiguous, testable specification.
- **What it does:** Interviews the human branch-by-branch in one continuous context, then writes the glossary, ADRs, derived atomic requirements, and `specs/spec.md`.
- **Skills used:** `grill-me`, `write-adr`, `derive-requirements`, `write-spec`.
- **Boundaries:** `:ro` on `specs/hlr.yaml` and `baseline.lock.json`; `:rw` on `glossary.yaml`, `adr/`, `requirements.yaml`, `spec.md`; hidden `product/`, `tests/component/`, `holdout/`.

### `spec-auditor`
- **Filled by:** Agent (`agy` / Claude 5.5, Model Family B).
- **Goal:** Catch contradictions, missing non-goals, and untestable wording before baseline freeze.
- **What it does:** Audits `specs/hlr.yaml` before grilling and cross-checks all `specs/` files before Gate 1 without editing anything or resolving conflicts alone.
- **Skills used:** `review-hlr`, `consistency-check`.
- **Boundaries:** `:ro` on `specs/`; writes nothing; hidden `product/`, `tests/component/`, `holdout/`.

### `ticket-slicer`
- **Filled by:** Agent (`agy` / Gemini 4, Model Family A).
- **Goal:** Break a frozen baseline into small, vertical, independently testable GitHub tickets.
- **What it does:** Cuts the first ticket as an end-to-end tracer bullet and slices all remaining requirements into an acyclic dependency graph (DAG) with tight `allowed_paths`.
- **Skills used:** `slice-tickets`.
- **Boundaries:** `:ro` on `specs/`; writes nothing (emits validated JSON for GitHub issues); hidden `product/`, `tests/component/`, `holdout/`.

### `planner`
- **Filled by:** Agent (`agy` / Gemini 4, Model Family A).
- **Goal:** Give the implementer a minimal, file-exact test-first plan in a fresh context.
- **What it does:** First compacts relevant code paths and invariants from `product/`, then plans exact `red` ticket tests, target edits, and verification commands.
- **Skills used:** `research-codebase`, `plan-ticket`.
- **Boundaries:** `:ro` on `specs/`, `product/`, `tests/component/`; writes nothing; hidden `holdout/`.

### `implementer`
- **Filled by:** Agent (`agy` / Gemini 4, Model Family A).
- **Goal:** Deliver one vertical slice cleanly inside `product/` using ticket-level test-first.
- **What it does:** Writes failing ticket tests first, builds the implementation, diagnoses unexpected failures via root-cause debugging, and proves fresh green results before handoff.
- **Skills used:** `implement-ticket`, `systematic-debugging`, `verification-before-completion`.
- **Boundaries:** `:ro` on `specs/` and `tests/component/`; `:rw` on `product/` only; hidden `holdout/` and `.git`.

### `reviewer`
- **Filled by:** Agent (`agy` / Claude 5.5, Model Family B).
- **Goal:** Independently gate every PR before auto-merge so no spec drift or weak tests reach `main`.
- **What it does:** Runs a strict two-stage review (Stage 1 spec compliance, Stage 2 code and test quality) and emits structured approval or exact file/line findings.
- **Skills used:** `review-pr`.
- **Boundaries:** `:ro` on `specs/`, `product/`, `tests/component/`; writes nothing; hidden `holdout/`.

### `component-test-author`
- **Filled by:** Agent (`agy` / Claude 5.5, Model Family B).
- **Goal:** Build independent black-box component tests that the implementer can run but never alter.
- **What it does:** Writes executable interface tests in `tests/component/` strictly from `specs/` covering happy paths, boundaries, error codes, and determinism, tagged with `REQ-IDs`.
- **Skills used:** `write-component-tests`, `verification-before-completion`.
- **Boundaries:** `:ro` on `specs/`; `:rw` on `tests/component/`; hidden `product/` and `holdout/`.

### `holdout-test-author`
- **Filled by:** Agent (`agy` / Claude 5.5, Model Family B).
- **Goal:** Build locked end-to-end acceptance tests that prevent reward-hacking.
- **What it does:** Writes E2E user tests on orphan branch `holdout/main` (at least 30% derived from `specs/hlr.yaml` alone) and maintains `holdout/manifest.yaml`.
- **Skills used:** `write-holdout-tests`, `verification-before-completion`.
- **Boundaries:** `:ro` on `specs/`; `:rw` on `holdout/`; hidden `product/` and `tests/component/`.

### `defect-analyst`
- **Filled by:** Agent (`agy` / Claude 5.5, Model Family B).
- **Goal:** Ensure every post-integration bug triggers a double fix in both product and factory.
- **What it does:** Triages incoming defects (`duplicate`, `user-error`, `bugfix`, `req-change`), finds the primary escape cause, updates `error-classes.yaml` and `experiments.yaml`, and proposes a code validator or pruned rule.
- **Skills used:** `triage-defect`, `escape-analysis`, `rule-hygiene`.
- **Boundaries:** `:ro` on `specs/`, `product/`, `tests/component/`, `factory/`; `:rw` on `factory/registry/`; hidden `holdout/`.

### `role-auditor`
- **Filled by:** Agent (`agy` / Claude 5.5, Model Family B).
- **Goal:** Prevent silent architectural, test, operational, and governance rot over years of maintenance.
- **What it does:** Audits the project across 5 perspectives (max 5 findings per run) and classifies surviving mutation-test mutants into real test gaps vs equivalent mutants.
- **Skills used:** `role-audit`, `mutation-audit`, `rule-hygiene`.
- **Boundaries:** `:ro` on `specs/`, `product/`, `tests/component/`, `factory/`, `.agents/`; writes nothing; hidden `holdout/`.

### `exploratory-qa` (Optional)
- **Filled by:** Agent (`agy` / Gemini 4 Carbon, Model Family A).
- **Goal:** Catch real usability gaps and edge-case crashes on release candidates before users do.
- **What it does:** Exercises the built release artifact like a hostile end user without reading source code and files reproducible defect or enhancement reports.
- **Skills used:** `exploratory-qa`.
- **Boundaries:** `:ro` on `specs/hlr.yaml` and `specs/spec.md` plus built binary; writes nothing; hidden `product/`, `tests/component/`, `holdout/`.

## 3. Skill Catalog and Automatic Activation

### How Skills Activate
- **Interactive (`agy`):** Antigravity discovers `.agents/skills/*/SKILL.md` automatically via progressive disclosure. Only `name` and `description` sit in context; full instructions load when a task matches the trigger description.
- **Isolated runs (`factory run <role>`):** The host stages **only** the skills assigned in `.agents/roles/<role>.md` into `/workspace/.agents/skills/`, names them in the prompt header, and passes `schema.json` via `agy --json-schema` when a skill defines a structured output contract.
- **Zero dead skills:** `factory validate` rejects any role without skills, any orphan skill not assigned to a role, and any invalid `schema.json`.

### Complete Skill Catalog (21 Skills)

| Skill | Origin | Goal | Role(s) | Schema |
| --- | --- | --- | --- | --- |
| `review-hlr` | Spec gate | Catch contradictions, gaps, and untestable HLR wording before grilling | `spec-auditor` | `schema.json` |
| `grill-me` | Pocock / Grilling | Interview human branch-by-branch (one question at a time) until all 9 design topics settle | `specifier` | prose |
| `write-adr` | MADR | Record each settled structural or stack choice as an immutable ADR (max 60 lines) | `specifier` | markdown |
| `derive-requirements` | Spec-Driven Dev | Turn HLR + grilling + ADRs into atomic, measurable `REQ-NNNN` linked to `parent_id` | `specifier` | YAML |
| `write-spec` | Pocock | Maintain concise `specs/spec.md` mapping every `REQ-NNNN`, contract, ADR, and test seam | `specifier` | markdown |
| `consistency-check` | 2nd-model gate | Cross-check HLR, requirements, glossary, ADRs, and spec with zero self-resolution | `spec-auditor` | `schema.json` |
| `slice-tickets` | Pocock | Split frozen spec into vertical tracer-bullet GitHub slices with acyclic `depends_on` | `ticket-slicer` | `schema.json` |
| `research-codebase` | Dex Horthy (RPI 1) | Compact relevant file paths, data flows, and invariants before planning | `planner` | `schema.json` |
| `plan-ticket` | Horthy / Superpowers | Produce file-exact `red` tests, edits inside `allowed_paths`, and verify commands | `planner` | `schema.json` |
| `implement-ticket` | Pocock / Fowler | Execute ticket-level test-first (red -> green -> refactor) strictly inside `product/` | `implementer` | `AgentRunResult` |
| `systematic-debugging` | Superpowers | Enforce 4-phase root-cause diagnosis (reproduce, isolate, prove, minimal fix) on failure | `implementer` | process |
| `verification-before-completion` | Superpowers | Block any completion claim without fresh command output after the final edit | `implementer`, test authors | process |
| `review-pr` | Superpowers | Run 2-stage second-model review: Stage 1 spec compliance, Stage 2 code and test quality | `reviewer` | `schema.json` |
| `write-component-tests` | StrongDM | Author blind black-box component tests in `tests/component/` from `specs/` alone | `component-test-author` | tests |
| `write-holdout-tests` | StrongDM | Author locked E2E acceptance tests on `holdout/main` (>= 30% HLR-only) | `holdout-test-author` | manifest + tests |
| `exploratory-qa` | External QA | Exercise release candidates as a hostile end user without code visibility | `exploratory-qa` | reports |
| `triage-defect` | Defect loop | Classify reports into `duplicate`, `user-error`, `bugfix` (`REQ-ID`), or `req-change` | `defect-analyst` | `schema.json` |
| `escape-analysis` | Double fix | Identify primary escape cause, update `error-classes.yaml`, prescribe product + factory fix | `defect-analyst` | registry |
| `mutation-audit` | Meta mutation | Separate real test gaps from equivalent mutants and propose exact killing tests | `role-auditor` | `schema.json` |
| `role-audit` | Multi-role review | Emit max 5 prioritized decisions across user, architecture, test, ops, and anti-rot | `role-auditor` | `schema.json` |
| `rule-hygiene` | Anti-rot | Turn deterministic rules into code validators and prune stale or duplicate prose rules | `defect-analyst`, `role-auditor` | process |

## 4. How to Get Started (Empty Factory to First Release)

Follow these 9 steps in order when `specs/` and `product/` are empty. Never skip Gate 1 or the factory selftest.

### Step 1: Verify Host and Build Container Images
```bash
uv sync --directory factory
uv run --directory factory factory doctor
uv run --directory factory factory selftest
podman build -t localhost/tracewerk-agent:latest -f factory/containers/Containerfile.agent factory
podman build -t localhost/tracewerk-verify:latest -f factory/containers/Containerfile.verify factory
```
Confirm `factory doctor` is 6/6 OK and `factory selftest` is 8/8 PASS.

### Step 2: Configure GitHub Control Plane
```bash
uv run --directory factory factory init-github
```
On GitHub, enable branch protection on `main` (require `pr-gate.yml` and `ci.yml` status checks, allow auto-merge), create the `release-approval` environment with yourself as required reviewer, and create Milestone `baseline-1`.

### Step 3: Write High-Level Requirements (Human Only)
Edit `specs/hlr.yaml` by hand with a small set of durable `HLR-0001`, `HLR-0002`, ... entries defining what Tracewerk must achieve. Commit and push.

### Step 4: Audit HLR Before Grilling
Run `spec-auditor` with `review-hlr` to catch contradictions, missing non-goals, or vague wording before investing time in detailed specs:
```bash
uv run --directory factory factory run spec-auditor --skill review-hlr \
  --prompt "Audit specs/hlr.yaml and emit clarification findings."
```
Refine `specs/hlr.yaml` until `review-hlr` returns `status: "ok"`.

### Step 5: Grill and Produce Baseline 1 Specs
Start an interactive `agy` session acting as `specifier` using `grill-me`. Answer all 9 design-tree branches one question at a time. In the **same** session (no context reset), let `specifier` populate:
1. `specs/glossary.yaml`
2. `specs/adr/0001-*.md` (accepted architecture and stack decisions)
3. `specs/requirements.yaml` (`derive-requirements`, every `REQ-NNNN` linked to `parent_id`)
4. `specs/spec.md` (`write-spec`, `## Open Questions` set to `None.`)

### Step 6: Second-Model Consistency Check and Gate 1 Freeze
```bash
uv run --directory factory factory run spec-auditor --skill consistency-check \
  --prompt "Cross-check all files in specs/ before Baseline 1 freeze."
```
Once `consistency-check` returns `status: "ok"` and you approve the specs, freeze Baseline 1:
```bash
uv run --directory factory factory gate entry --baseline baseline-1
uv run --directory factory factory gate ticket
```
Commit `specs/baseline.lock.json` and push to `main`. From this point on, `specs/` is frozen for implementers.

### Step 7: Slice Vertical Tickets and Write Blind Tests in Parallel
1. Run `ticket-slicer` (`slice-tickets`) to produce vertical tracer-bullet tickets and open them as GitHub Issues under Milestone `baseline-1` (`type:slice`, `status:open`).
2. In parallel, run `component-test-author` (`write-component-tests`) to populate `tests/component/` on `main`, and run `holdout-test-author` (`write-holdout-tests`) against a temporary worktree of `holdout/main` to write locked E2E tests and `manifest.yaml`.

### Step 8: Run the Inner Ticket Loop
Pick the first ready ticket (the tracer bullet with no open dependencies):
1. `planner` runs `research-codebase` + `plan-ticket` in a fresh context.
2. `implementer` runs `implement-ticket` in Rootless Podman (`specs/:ro`, `tests/component/:ro`, `product/:rw`), opens a PR labeled `role:implementer`.
3. `pr-gate.yml` + `ci.yml` + `reviewer` (`review-pr`, 2-stage) verify the PR.
4. Green PR auto-merges to `main`; red PR loops back to `implementer` (< 3 strikes). Repeat until every ticket in `baseline-1` is `status:done`.

### Step 9: Exit Gate and Human Release (Gate 3 and Gate 4)
Trigger `.github/workflows/release.yml` (`workflow_dispatch`) with `milestone: baseline-1` and `release_tag: v0.1.0`. GitHub runs Exit Gate (combining `main` and `holdout/main`), uploads the immutable evidence bundle, pauses at `release-approval` for your sign-off, and publishes the GitHub Release.

## 5. Day-to-Day Operations

### Adding or Changing a Requirement
Requirements never enter `product/` directly. Every scope change follows the outer loop:
1. Edit `specs/hlr.yaml` (or open a change proposal from a triaged defect).
2. Run `spec-auditor` (`review-hlr`), then `specifier` (`grill-me`, new ADR if structure changes, update `requirements.yaml` and `spec.md`).
3. Run `spec-auditor` (`consistency-check`). Fix any findings until `status: "ok"`.
4. Freeze a new baseline: `uv run --directory factory factory gate entry --baseline baseline-2` and create Milestone `baseline-2` on GitHub.
5. Run `ticket-slicer` for the delta slices, update blind tests via `component-test-author` and `holdout-test-author`, and execute the inner loop.

### Enforcing New Tests or Raising Quality Floors
Use the right layer for the invariant you want to enforce permanently:
- **New behavioral contract:** Add or tighten tests via `component-test-author` (`tests/component/`, read-only for implementers) or `holdout-test-author` (`holdout/main`, hidden from implementers).
- **Kill weak assertions (mutation testing):** Run mutation tests, then run `role-auditor` (`mutation-audit`) to turn surviving mutants into concrete missing-test issues.
- **Raise numeric quality floors (Ratchet):** After improving coverage, mutation score, or traceability, run:
  ```bash
  uv run --directory factory factory ratchet update --metrics-json '{"line_coverage_pct": 85.0}'
  ```
  The ratchet floor moves up automatically and CI blocks any future regression unless a human adds `ratchet:human-override` with written rationale.
- **New structural or naming rule:** Add a deterministic check to `factory/src/factory/validate.py` instead of prose (per `rule-hygiene`).

### Reporting and Fixing a Bug (Defect Loop)
1. File a GitHub Issue using `.github/ISSUE_TEMPLATE/defect.yml` (minimal reproduction, actual vs expected behavior, linked `REQ-ID` or `NEW-REQ`).
2. Run `defect-analyst` with `triage-defect`:
   - `duplicate` or `user-error`: close with reference or improve error message.
   - `bugfix`: creates a slice ticket linked to the violated `REQ-NNNN` requiring a failing regression test first, then runs through the inner loop (`planner` -> `implementer` -> `reviewer` -> auto-merge).
   - `req-change`: routes into the outer loop above to freeze a new baseline.
3. **Mandatory double fix before closing:** Run `defect-analyst` (`escape-analysis` + `rule-hygiene`). Record the error class in `factory/registry/error-classes.yaml`, log the lesson in `factory/registry/experiments.yaml`, and land the factory guard (new test pattern, validator, or pruned rule).

### Handling a HALT or Clarification Escalation
When an agent detects a spec contradiction or fails 3 times on the same finding, the loop stops and labels the issue `gate:halt` (or opens a `type:clarification` issue):
1. Read the cited files, IDs, and agent recommendation in the issue.
2. Write your decision into the issue (and update `specs/` via a new baseline if the spec had a conflict).
3. Remove `gate:halt`, restore `status:open`, and re-trigger the step.

### Triggering Agent Runs (CLI vs GitHub Automation)
- **Manual local trigger (Rootless Podman):**
  ```bash
  uv run --directory factory factory run <role> --skill <skill> --issue <nr> --prompt "<order>"
  ```
  Add `--dry-run` first to inspect the exact hardened `podman run` command, mounts, and `--json-schema`.
- **GitHub-driven trigger (Self-Hosted Podman Runner):** Add label `run:agent` to an issue or trigger `.github/workflows/dispatch.yml` manually with `role` and `issue`.
- **Automatic no-AI checks (GitHub-hosted):**
  - Every PR runs `pr-gate.yml` (anti-rot, schemas, role path guard) and `ci.yml` (lint, tests, selftest, ratchet).
  - Every night at 03:00 UTC `nightly.yml` runs the second-line audit and automatically opens a `type:defect` (`severity:escape`) issue on any regression.

### Running Periodic Audits and Release QA
- **Architecture and anti-rot audit:** Run `role-auditor` (`role-audit`) per milestone or monthly; review its max 5 `type:audit` issues and accept or reject each proposed decision.
- **Pre-release user testing (optional):** Run `exploratory-qa` against the built release candidate before approving Gate 4; route any discovered bugs through the Defect Loop.

## 6. Core Principles and Anti-Rot Summary

- **Agent = Model + Harness:** Quality comes from deterministic guards (validators, container mounts, ratchet), not long prose prompts.
- **Conflict means HALT:** Precedence is `specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan.
- **Day-1 anti-rot checks:** Hard line caps (`AGENTS.md` <= 80, rules <= 50, roles <= 40, skills <= 150, ADRs <= 60), hyphen-only filenames, lossless 300 DPI title-free PNG diagrams, zero em-dashes, ratchet floors, mandatory double-fix escape analysis, and `factory selftest` (8/8 live verification).
