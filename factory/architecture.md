# Factory Architecture

Design of the agentic software factory for **Tracewerk**: simple structures, hard isolation, zero rot, and long-term autonomous operation.

## 1. Repository Layout and Container Isolation

![Repository Layout and Container Isolation](assets/repo-and-isolation.jpg)

All artifacts live in **one GitHub repository** (`hgn/tracewerk`, SHA-256), split into **6 top-level folders on `main`** and one isolated **orphan branch `holdout/main`**:

```text
tracewerk/                          # Branch: main
├── AGENTS.md                       # <= 80 lines: entry point, precedence, commands
├── README.md                       # <= 50 lines: human overview
├── .agents/                        # Standard: agentskills.io + Antigravity
│   ├── rules/                      # 4 always-on base rules (<= 50 lines/file)
│   ├── roles/                      # 13 role cards (YAML mounts + <= 40 lines)
│   └── skills/<name>/SKILL.md      # 15 progressive skills (<= 150 lines, on-demand)
├── .github/                        # Control plane: issue forms, CODEOWNERS, 5 CI workflows
├── specs/                          # Single :ro contract (HLR, reqs, glossary, spec, ADRs, lock)
├── factory/                        # Deterministic engine (Python / uv), containers, config, registries
├── product/                        # App code + unit tests (implementer :rw; empty until sign-off)
└── tests/component/                # Independent component tests (implementer :ro, executable)

Branch holdout/main                 # Orphan branch with zero shared Git history
├── manifest.yaml                   # test_id -> req_ids (partly HLR-only)
└── tests/                          # Locked E2E acceptance tests (mounted at Exit Gate only)
```

### Why This Layout
- **No `docs/` graveyard and no log bloat in Git:** ADRs live in `specs/adr/` as part of the single `:ro` contract. Telemetry and release snapshots go to GitHub Actions and Release Artifacts.
- **Structured YAML/JSON over prose:** `hlr.yaml`, `requirements.yaml`, `glossary.yaml`, `roles.toml`, `budgets.toml`, and `ratchet.json` are concise and 100% machine-validated.
- **Physical isolation in a single repo:** Only the host orchestrator (`factory`) holds `.git` and `GH_TOKEN`. Every Rootless Podman container runs hardened (`--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`) on a `.git`-free snapshot with strict `:ro` and `:rw` mounts. Hidden paths do not exist inside the container.

## 2. Roles, Model Independence, and Interactions

![Roles, Model Independence and Loops](assets/roles-and-loops.jpg)

Hard rule: **Author != Verifier != Merger**, and **builder model family != verifier and test-author model family** (enforced by `factory validate` from `factory/config/roles.toml`).

| Role | Engine / Family | Mount `:ro` | Mount `:rw` | Hidden | Hands off to |
| --- | --- | --- | --- | --- | --- |
| **Human Operator** | Human | all | `specs/hlr.yaml`, gates | none | `req-reviewer`, `specifier`, Gate 1, Gate 4 |
| **Coordinator / Gates / CI** | Deterministic (no AI) | all | GitHub / locks | none | Runs roles, enforces 3-strikes, ratchet, auto-merge |
| `req-reviewer` | `agy` / Claude 5.5 | `specs` | none | `product`, `tests`, `holdout` | Human (`clarification` issues) |
| `specifier` | `agy` / Gemini 4 | `specs/hlr.yaml` | `glossary`, `adr`, `spec.md` | `product`, `tests`, `holdout` | `req-author` (same context) |
| `req-author` | `agy` / Gemini 4 | `hlr`, `glossary`, `adr`, `spec` | `specs/requirements.yaml` | `product`, `tests`, `holdout` | `consistency-checker` |
| `consistency-checker` | `agy` / Claude 5.5 | `specs` | none | `product`, `tests`, `holdout` | Human (Gate 1: baseline freeze) |
| `ticket-slicer` | `agy` / Gemini 4 | `specs` | none | `product`, `tests`, `holdout` | GitHub Issues (`type:slice`) |
| `planner` | `agy` / Gemini 4 | `specs`, `product`, `tests/component` | none | `holdout` | `implementer` (plan JSON, fresh context) |
| `implementer` | `agy` / Gemini 4 | `specs`, `tests/component` | `product` | `holdout` | Host diff guard -> PR -> `reviewer` and CI |
| `reviewer` | `agy` / Claude 5.5 | `specs`, `product`, `tests/component` | none | `holdout` | Auto-merge (`ok`) or findings to `implementer` |
| `component-test-author` | `agy` / Claude 5.5 | `specs` | `tests/component` | `product`, `holdout` | `main` (`:ro` for `implementer`) |
| `holdout-test-author` | `agy` / Claude 5.5 | `specs` | `holdout` | `product`, `tests/component` | `holdout/main` (run at Exit Gate only) |
| `escape-analyst` | `agy` / Claude 5.5 | `specs`, `product`, `tests`, `factory` | `factory/registry` | `holdout` | Double fix: product ticket + factory guard |
| `role-auditor` | `agy` / Claude 5.5 | `specs`, `product`, `tests`, `factory`, `.agents` | none | `holdout` | Human (`type:audit` decision issues) |
| `exploratory-qa` (opt.) | `agy` / Gemini 4 | `specs/hlr.yaml`, `specs/spec.md` | none | `product`, `tests`, `holdout` | Human / `defect` issues on release candidate |

`AgentAdapter` allows switching any role to `claude` or `codex` in `factory/config/roles.toml` with zero code changes.

## 3. Core Principles and Anti-Rot Guards

- **Agent = Model + Harness:** Quality comes from deterministic guards (validators, container mounts, ratchet), not long prose prompts.
- **Fresh context per step:** Each container receives only `AGENTS.md`, `.agents/rules/`, its own role card, and its own skills to stay in the 40 to 60% smart context zone.
- **Conflict means HALT:** Precedence is `specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan. No agent resolves a contradiction alone.
- **Semi-autonomous loops and 4 gates:**
  1. **Gate 1 (Entry Gate):** Human signs off `specs/` -> `factory gate entry` writes `specs/baseline.lock.json` (SHA-256).
  2. **Gate 2 (Ticket Gate):** Frozen baseline is intact and `## Open Questions` is empty.
  3. **Inner Loop:** Ticket-level test-first -> CI + component tests + second-model reviewer -> **auto-merge** on green; **HALT** after 3 identical findings or budget limit.
  4. **Gate 3 (Exit Gate, `--network=none`) and Gate 4 (Release):** Unit + component + holdout + ratchet. Holdout failures return only `{test_id, req_ids, status, observed_behavior}` (never test source). Human approves the release with the evidence bundle.
- **Day-1 anti-rot checks:** Hard line caps (`AGENTS.md` <= 80, rules <= 50, roles <= 40, skills <= 150, ADRs <= 60), hyphen-only filenames, no em-dashes, ratchet (`factory/config/ratchet.json`), mandatory escape analysis on every defect, and `factory selftest` (8-point verification).
