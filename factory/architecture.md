# Factory Architecture

Design of the agentic software factory for **Tracewerk**: simple structures, hard isolation, zero rot, and long-term autonomous operation.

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

Hard rule: **Author != Verifier != Merger**, and **builder model family != verifier and test-author model family** (enforced by `factory validate` from `factory/config/roles.toml`).

| Role | Engine / Family | Mount `:ro` | Mount `:rw` | Hidden | Assigned Skills |
| --- | --- | --- | --- | --- | --- |
| **Human Operator** | Human | all | `specs/hlr.yaml`, gates | none | Owns intent, Gate 1, Gate 4, HALT escalations |
| **Engine / Gates / CI** | Deterministic (no AI) | all | GitHub / locks | none | Runs roles, 3-strikes, ratchet, auto-merge |
| `specifier` | `agy` / Gemini 4 | `hlr.yaml`, `baseline.lock.json` | `glossary`, `adr`, `requirements`, `spec.md` | `product`, `tests`, `holdout` | `grill-me`, `write-adr`, `derive-requirements`, `write-spec` |
| `spec-auditor` | `agy` / Claude 5.5 | `specs` | none | `product`, `tests`, `holdout` | `review-hlr`, `consistency-check` |
| `ticket-slicer` | `agy` / Gemini 4 | `specs` | none | `product`, `tests`, `holdout` | `slice-tickets` |
| `planner` | `agy` / Gemini 4 | `specs`, `product`, `tests/component` | none | `holdout` | `research-codebase`, `plan-ticket` |
| `implementer` | `agy` / Gemini 4 | `specs`, `tests/component` | `product` | `holdout` | `implement-ticket`, `systematic-debugging`, `verification-before-completion` |
| `reviewer` | `agy` / Claude 5.5 | `specs`, `product`, `tests/component` | none | `holdout` | `review-pr` |
| `component-test-author` | `agy` / Claude 5.5 | `specs` | `tests/component` | `product`, `holdout` | `write-component-tests`, `verification-before-completion` |
| `holdout-test-author` | `agy` / Claude 5.5 | `specs` | `holdout` | `product`, `tests/component` | `write-holdout-tests`, `verification-before-completion` |
| `defect-analyst` | `agy` / Claude 5.5 | `specs`, `product`, `tests`, `factory` | `factory/registry` | `holdout` | `triage-defect`, `escape-analysis`, `rule-hygiene` |
| `role-auditor` | `agy` / Claude 5.5 | `specs`, `product`, `tests`, `factory`, `.agents` | none | `holdout` | `role-audit`, `mutation-audit`, `rule-hygiene` |
| `exploratory-qa` (opt.) | `agy` / Gemini 4 | `specs/hlr.yaml`, `specs/spec.md` | none | `product`, `tests`, `holdout` | `exploratory-qa` |

`AgentAdapter` lets you switch any role to `claude` or `codex` in `factory/config/roles.toml` with zero code changes.

## 3. Skill Catalog and Automatic Activation

### How Skills Activate
- **Interactive (`agy`):** Antigravity discovers `.agents/skills/*/SKILL.md` automatically via progressive disclosure. Only `name` and `description` sit in context; full instructions load when a task matches the trigger description.
- **Isolated runs (`factory run <role>`):** The host stages **only** the skills assigned in `.agents/roles/<role>.md` into `/workspace/.agents/skills/`, names them in the prompt header, and passes `schema.json` via `agy --json-schema` whenever a skill defines a structured output contract.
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

## 4. Core Principles and Anti-Rot Guards

- **Agent = Model + Harness:** Quality comes from deterministic guards (validators, container mounts, ratchet), not long prose prompts.
- **Conflict means HALT:** Precedence is `specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan. No agent resolves a conflict alone.
- **Semi-autonomous loops and 4 gates:**
  1. **Gate 1 (Entry Gate):** Human signs off `specs/` -> `factory gate entry` writes `specs/baseline.lock.json` (SHA-256).
  2. **Gate 2 (Ticket Gate):** Frozen baseline is intact and `## Open Questions` is empty.
  3. **Inner Loop:** Ticket-level test-first -> CI + component tests + 2-stage reviewer -> **auto-merge** on green; **HALT** after 3 identical findings or budget limit.
  4. **Gate 3 (Exit Gate, `--network=none`) and Gate 4 (Release):** Unit + component + holdout + ratchet. Holdout failures return only `{test_id, req_ids, status, observed_behavior}` (never test source). Human approves release with evidence bundle.
- **Day-1 anti-rot checks:** Hard line caps (`AGENTS.md` <= 80, rules <= 50, roles <= 40, skills <= 150, ADRs <= 60), hyphen-only filenames, lossless 300 DPI title-free PNG diagrams, no em-dashes, ratchet (`factory/config/ratchet.json`), mandatory escape analysis, and `factory selftest` (8-point live verification).
