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
- **Structured YAML/JSON over prose:** `hlr.yaml`, `requirements.yaml`, `glossary.yaml`, `roles.toml`, `budgets.toml`, `ratchet.json`, and `diagram-palette.yaml` are short and machine-readable.
- **Physical isolation in one repo:** Only the host orchestrator (`factory`) holds `.git` and `GH_TOKEN`. Every Rootless Podman container runs hardened (`--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`) on a `.git`-free snapshot with strict read-only and read-write mounts. Hidden paths do not exist inside the container.

## 2. Roles, Model Independence, and Interactions

![Factory roles, model independence, gates, and feedback loops](assets/roles-and-loops.png)

Hard rule: **Author != Verifier != Merger**, and **builder model family != verifier and test-author model family** (enforced by `factory validate` from `factory/config/roles.toml`). The factory uses **Google Gemini 4 (`agy`)** for builder roles (`hydrogen-high` as the fast low-cost workhorse, `neon` for spec/planning) and **Claude Code CLI (`claude` / `sonnet`)** for independent verification and blind test authoring (zero Codex models; `sonnet` keeps the 20 EUR Claude Pro budget sustainable). `AgentAdapter` switches cleanly between `agy` and `claude` via `factory/config/roles.toml` with zero code changes.

> [!NOTE]
> **Who writes the product code?** Only **one** role ever writes application code and unit tests in `product/`: **`implementer`** (`agy` / `gemini-4-hydrogen-high`). All other 10 agent roles are read-only or blind toward `product/`. They prepare specs and plans beforehand, verify outputs independently afterward, or harden the factory after defects.

### How Roles Hand Off Work (No Shared Chat, No Polling)

![Inner ticket loop handoff across trigger, host orchestrator, ephemeral Podman containers, and GitHub outcomes](assets/inner-loop-handoff.png)

Agents **never talk directly to each other** and never poll GitHub in a background loop:
- **Trigger (push or manual, zero polling):** You either run `factory ticket --issue <nr>` at your terminal, or attach the GitHub label `run:agent` (or trigger `dispatch.yml`), which pushes an event to your local self-hosted Podman runner.
- **Gate 2 (`Ticket Gate`):** Before any slice runs, the host verifies `specs/baseline.lock.json` (SHA-256 intact) and confirms `## Open Questions` is empty. Gate 2 is a contract safety lock, not a queue poller.
- **Host-mediated handoffs (`planner` -> `implementer` -> `reviewer`):** The host spawns an ephemeral `planner` container, collects its validated Plan JSON (`schema.json`), and destroys the container. Next, it spawns a fresh `implementer` container passing that Plan JSON as input, verifies the `product/` diff against `allowed_paths`, opens the PR, and destroys the container. Finally, it spawns a fresh `reviewer` container (`claude` / `sonnet`) to run the two-stage review. On `changes_requested`, the host passes the findings to a fresh `implementer` container (up to 3 identical strikes before `gate:halt`).

### Human Operator

**Owner:** Human (single operator today; boundaries scale to a team) \
**Skills:** None (human judgment)

Owns product intent, settles design trade-offs, resolves spec conflicts, and signs off high-leverage gates. Writes `specs/hlr.yaml`, answers grilling questions, freezes baselines at Gate 1, approves releases at Gate 4, and resolves `gate:halt` or `type:clarification` escalations.

| Path | Access | Why |
| --- | --- | --- |
| `specs/hlr.yaml`, protected `CODEOWNERS` paths | Read / Write | Only humans define high-level intent and approve governance changes |
| All branches and GitHub environments | Full access | Holds final sign-off authority on baselines, overrides, and releases |

### Coordinator, Gates, and Second-Line CI

**Owner:** Deterministic software (`factory` Python CLI + GitHub Actions, no AI) \
**Skills:** None (pure code)

Guarantees isolation, repeatability, path guards, and metric floors without trusting any LLM. Stages `.git`-free workspaces, runs hardened Podman containers, verifies diffs, locks baselines with SHA-256, runs all CI workflows, enforces 3-strikes HALT, and triggers auto-merge.

| Path | Access | Why |
| --- | --- | --- |
| `.git`, `GH_TOKEN`, all branches | Full access (host/CI only) | Isolates Git history and credentials outside every agent container |
| `specs/baseline.lock.json`, `factory/config/ratchet.json` | Read / Write | Computes tamper-proof SHA-256 locks and raises metric floors automatically |

### Specifier (`specifier`)

**Owner:** Agent (`agy` / `gemini-4-neon-xhigh`, Model Family A) \
**Skills:** `grill-me`, `write-adr`, `derive-requirements`, `write-spec`

Turns high-level human intent into a complete, unambiguous, testable specification. Interviews the human branch-by-branch in one continuous context, then writes the glossary, ADRs, derived atomic requirements, and `specs/spec.md`.

| Path | Access | Why |
| --- | --- | --- |
| `specs/hlr.yaml`, `specs/baseline.lock.json` | Read-only | Agents must never alter human-authored high-level intent or frozen locks |
| `specs/glossary.yaml`, `specs/adr/`, `specs/requirements.yaml`, `specs/spec.md` | Read / Write | Owns authoring of the detailed contract from settled grilling decisions |
| `product/`, `tests/component/`, `holdout/` | Hidden | Keeps specification clean from implementation details and locked tests |

### Spec Auditor (`spec-auditor`)

**Owner:** Agent (`claude` / `sonnet`, effort `high`, Model Family B) \
**Skills:** `review-hlr`, `consistency-check`

Catches contradictions, missing non-goals, and untestable wording before baseline freeze. Audits `specs/hlr.yaml` before grilling and cross-checks all `specs/` files before Gate 1 using a second model family.

| Path | Access | Why |
| --- | --- | --- |
| `specs/` | Read-only | Audits the complete contract without silently rewriting or resolving conflicts |
| `product/`, `tests/component/`, `holdout/` | Hidden | Spec quality must stand on its own without peeking at code or tests |

### Ticket Slicer (`ticket-slicer`)

**Owner:** Agent (`agy` / `gemini-4-hydrogen-high`, Model Family A) \
**Skills:** `slice-tickets`

Breaks a frozen baseline into small, vertical, independently testable GitHub tickets. Cuts the first slice as an end-to-end tracer bullet and emits an acyclic dependency graph (DAG) with tight `allowed_paths`.

| Path | Access | Why |
| --- | --- | --- |
| `specs/` | Read-only | Slices strictly from the frozen contract and emits validated ticket JSON |
| `product/`, `tests/component/`, `holdout/` | Hidden | Prevents horizontal code-shaped slicing or leaking holdout scenarios |

### Planner (`planner`)

**Owner:** Agent (`agy` / `gemini-4-neon-high`, Model Family A) \
**Skills:** `research-codebase`, `plan-ticket`

Prepares a minimal, file-exact test-first plan for one ticket in a fresh context. First compacts relevant code paths and invariants from `product/`, then specifies exact `red` ticket tests, target edits, and verification commands.

| Path | Access | Why |
| --- | --- | --- |
| `specs/`, `product/`, `tests/component/` | Read-only | Reads existing interfaces and contracts without writing premature code |
| `holdout/` | Hidden | Plans must never tailor code to locked acceptance tests |

### Implementer (`implementer`)

**Owner:** Agent (`agy` / `gemini-4-hydrogen-high`, Model Family A) \
**Skills:** `implement-ticket`, `systematic-debugging`, `verification-before-completion`

Delivers one vertical slice inside `product/` using ticket-level test-first discipline. Writes failing ticket tests first, builds the implementation, uses systematic root-cause debugging on failure, and proves fresh green results before handoff.

> [!TIP]
> **Language and domain skills:** The factory core stays language-agnostic until Baseline 1 ADRs pick the product tech stack. Once the stack and domain formats are settled (for example, Rust, Go, TypeScript, UI, or ReqIF), add dedicated language and domain skills under `.agents/skills/` and list them in `.agents/roles/implementer.md` (and `reviewer.md`). `factory` then stages them automatically into the container.

| Path | Access | Why |
| --- | --- | --- |
| `specs/`, `tests/component/` | Read-only | Must follow the contract and run component tests without altering them |
| `product/` | Read / Write | Scoped strictly to product source code and unit tests |
| `holdout/`, `.git` | Hidden | Prevents test cheating, reward-hacking, and Git history leaks |

### PR Reviewer (`reviewer`)

**Owner:** Agent (`claude` / `sonnet`, effort `medium`, Model Family B) \
**Skills:** `review-pr`

Independently gates every pull request before auto-merge so spec drift and weak tests never reach `main`. Runs a strict two-stage review (Stage 1 spec compliance, Stage 2 code and test quality) and emits structured approval or exact file/line findings.

| Path | Access | Why |
| --- | --- | --- |
| `specs/`, `product/`, `tests/component/` | Read-only | Verifies diff against contract and tests without editing code itself |
| `holdout/` | Hidden | Keeps final acceptance tests isolated from the per-PR review loop |

### Component Test Author (`component-test-author`)

**Owner:** Agent (`claude` / `sonnet`, effort `high`, Model Family B) \
**Skills:** `write-component-tests`, `verification-before-completion`

Builds independent black-box component tests that implementers execute but cannot modify. Writes interface tests covering happy paths, boundaries, error exit codes, and determinism, tagged with exact `REQ-IDs`.

| Path | Access | Why |
| --- | --- | --- |
| `specs/` | Read-only | Derives tests solely from the frozen behavioral contract |
| `tests/component/` | Read / Write | Sole writer of the independent component test suite |
| `product/`, `holdout/` | Hidden | Enforces true blind black-box testing without seeing implementation code |

### Holdout Test Author (`holdout-test-author`)

**Owner:** Agent (`claude` / `sonnet`, effort `high`, Model Family B) \
**Skills:** `write-holdout-tests`, `verification-before-completion`

Builds locked end-to-end acceptance tests that serve as the final check at Exit Gate. Derives at least 30% of scenarios strictly from `specs/hlr.yaml` alone and maintains `holdout/manifest.yaml`.

| Path | Access | Why |
| --- | --- | --- |
| `specs/` | Read-only | Derives end-user acceptance criteria strictly from approved requirements |
| `holdout/` (branch `holdout/main`) | Read / Write | Keeps locked E2E tests on an orphan branch separate from `main` |
| `product/`, `tests/component/` | Hidden | Guarantees independence from both product code and component tests |

### Defect Analyst (`defect-analyst`)

**Owner:** Agent (`claude` / `sonnet`, effort `medium`, Model Family B) \
**Skills:** `triage-defect`, `escape-analysis`, `rule-hygiene`

Ensures every post-integration bug triggers a double fix in both product and factory. Triages incoming defects (`duplicate`, `user-error`, `bugfix`, `req-change`), classifies the root escape cause, updates registries, and proposes deterministic guards or pruned rules.

| Path | Access | Why |
| --- | --- | --- |
| `specs/`, `product/`, `tests/component/`, `factory/` | Read-only | Traces where the defect slipped past requirements, tests, or harness |
| `factory/registry/` | Read / Write | Maintains `error-classes.yaml` and `experiments.yaml` across releases |
| `holdout/` | Hidden | Preserves holdout isolation even during defect analysis |

### Role Auditor (`role-auditor`)

**Owner:** Agent (`claude` / `sonnet`, effort `medium`, Model Family B) \
**Skills:** `role-audit`, `mutation-audit`, `rule-hygiene`

Prevents silent architectural, test, operational, and governance rot over years of maintenance. Emits at most 5 prioritized decisions across 5 perspectives and classifies surviving mutation-test mutants into real test gaps vs equivalent mutants.

| Path | Access | Why |
| --- | --- | --- |
| `specs/`, `product/`, `tests/component/`, `factory/`, `.agents/` | Read-only | Audits whole-system health without making unapproved opportunistic edits |
| `holdout/` | Hidden | Audits stay independent of locked release acceptance tests |

### Exploratory QA (`exploratory-qa`, Optional)

**Owner:** Agent (`agy` / `gemini-4-hydrogen-high`, Model Family A) \
**Skills:** `exploratory-qa`

Catches real usability gaps and edge-case crashes on release candidates before users do. Exercises the built artifact like a hostile end user and files reproducible defect or enhancement reports.

| Path | Access | Why |
| --- | --- | --- |
| `specs/hlr.yaml`, `specs/spec.md`, built release artifact | Read-only | Tests strictly as an external user from public docs and CLI/UI |
| `product/`, `tests/component/`, `holdout/` | Hidden | Prevents white-box bias so testing mirrors real user experience |

## 3. Skill Catalog and Automatic Activation

### How Skills Activate
- **Interactive (`agy`):** Antigravity discovers `.agents/skills/*/SKILL.md` automatically via progressive disclosure. Only `name` and `description` sit in context; full instructions load when a task matches the trigger description.
- **Isolated runs (`factory run <role>`):** The host stages **only** the skills assigned in `.agents/roles/<role>.md` into `/workspace/.agents/skills/`, names them in the prompt header, and passes `schema.json` via `agy --json-schema` when a skill defines a structured output contract.
- **Zero dead skills:** `factory validate` rejects any role without skills, any orphan skill not assigned to a role, and any invalid `schema.json`.

### Complete Skill Catalog (21 Skills)

| Skill | Origin | Goal | Role(s) | Schema |
| --- | --- | --- | --- | --- |
| [`review-hlr`](../.agents/skills/review-hlr/SKILL.md) | [Spec Gate / Osmani](https://addyosmani.com/blog/software-factories/) | Catch contradictions, gaps, and untestable HLR wording before grilling | `spec-auditor` | [`schema.json`](../.agents/skills/review-hlr/schema.json) |
| [`grill-me`](../.agents/skills/grill-me/SKILL.md) | [Matt Pocock](https://github.com/mattpocock/skills) | Interview human branch-by-branch (one question at a time) until all 9 design topics settle | `specifier` | prose |
| [`write-adr`](../.agents/skills/write-adr/SKILL.md) | [MADR](https://adr.github.io/madr/) | Record each settled structural or stack choice as an immutable ADR (max 60 lines) | `specifier` | markdown |
| [`derive-requirements`](../.agents/skills/derive-requirements/SKILL.md) | [Spec-Driven Dev](https://github.com/github/spec-kit) | Turn HLR + grilling + ADRs into atomic, measurable `REQ-NNNN` linked to `parent_id` | `specifier` | YAML |
| [`write-spec`](../.agents/skills/write-spec/SKILL.md) | [Matt Pocock](https://github.com/mattpocock/skills) | Maintain concise `specs/spec.md` mapping every `REQ-NNNN`, contract, ADR, and test seam | `specifier` | markdown |
| [`consistency-check`](../.agents/skills/consistency-check/SKILL.md) | [Osmani / 2nd Model](https://addyosmani.com/blog/software-factories/) | Cross-check HLR, requirements, glossary, ADRs, and spec with zero self-resolution | `spec-auditor` | [`schema.json`](../.agents/skills/consistency-check/schema.json) |
| [`slice-tickets`](../.agents/skills/slice-tickets/SKILL.md) | [Matt Pocock](https://github.com/mattpocock/skills) | Split frozen spec into vertical tracer-bullet GitHub slices with acyclic `depends_on` | `ticket-slicer` | [`schema.json`](../.agents/skills/slice-tickets/schema.json) |
| [`research-codebase`](../.agents/skills/research-codebase/SKILL.md) | [Dex Horthy (RPI 1)](https://ai.engineer/talks/context-engineering-for-complex-codebases) | Compact relevant file paths, data flows, and invariants before planning | `planner` | [`schema.json`](../.agents/skills/research-codebase/schema.json) |
| [`plan-ticket`](../.agents/skills/plan-ticket/SKILL.md) | [Horthy](https://ai.engineer/talks/context-engineering-for-complex-codebases) / [Superpowers](https://github.com/obra/superpowers) | Produce file-exact `red` tests, edits inside `allowed_paths`, and verify commands | `planner` | [`schema.json`](../.agents/skills/plan-ticket/schema.json) |
| [`implement-ticket`](../.agents/skills/implement-ticket/SKILL.md) | [Pocock](https://github.com/mattpocock/skills) / [Fowler](https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html) | Execute ticket-level test-first (red -> green -> refactor) strictly inside `product/` | `implementer` | `AgentRunResult` |
| [`systematic-debugging`](../.agents/skills/systematic-debugging/SKILL.md) | [Superpowers](https://github.com/obra/superpowers) | Enforce 4-phase root-cause diagnosis (reproduce, isolate, prove, minimal fix) on failure | `implementer` | process |
| [`verification-before-completion`](../.agents/skills/verification-before-completion/SKILL.md) | [Superpowers](https://github.com/obra/superpowers) | Block any completion claim without fresh command output after the final edit | `implementer`, test authors | process |
| [`review-pr`](../.agents/skills/review-pr/SKILL.md) | [Superpowers](https://github.com/obra/superpowers) | Run 2-stage second-model review: Stage 1 spec compliance, Stage 2 code and test quality | `reviewer` | [`schema.json`](../.agents/skills/review-pr/schema.json) |
| [`write-component-tests`](../.agents/skills/write-component-tests/SKILL.md) | [StrongDM](https://factory.strongdm.ai/) | Author blind black-box component tests in `tests/component/` from `specs/` alone | `component-test-author` | tests |
| [`write-holdout-tests`](../.agents/skills/write-holdout-tests/SKILL.md) | [StrongDM](https://factory.strongdm.ai/) | Author locked E2E acceptance tests on `holdout/main` (>= 30% HLR-only) | `holdout-test-author` | manifest + tests |
| [`exploratory-qa`](../.agents/skills/exploratory-qa/SKILL.md) | [StrongDM / External QA](https://factory.strongdm.ai/) | Exercise release candidates as a hostile end user without code visibility | `exploratory-qa` | reports |
| [`triage-defect`](../.agents/skills/triage-defect/SKILL.md) | [Anthropic Harness](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | Classify reports into `duplicate`, `user-error`, `bugfix` (`REQ-ID`), or `req-change` | `defect-analyst` | [`schema.json`](../.agents/skills/triage-defect/schema.json) |
| [`escape-analysis`](../.agents/skills/escape-analysis/SKILL.md) | [Osmani / Double Fix](https://addyosmani.com/blog/software-factories/) | Identify primary escape cause, update `error-classes.yaml`, prescribe product + factory fix | `defect-analyst` | registry |
| [`mutation-audit`](../.agents/skills/mutation-audit/SKILL.md) | [Meta Mutation Testing](https://arxiv.org/abs/2501.12862) | Separate real test gaps from equivalent mutants and propose exact killing tests | `role-auditor` | [`schema.json`](../.agents/skills/mutation-audit/schema.json) |
| [`role-audit`](../.agents/skills/role-audit/SKILL.md) | [Osmani / Multi-Role](https://addyosmani.com/blog/software-factories/) | Emit max 5 prioritized decisions across user, architecture, test, ops, and anti-rot | `role-auditor` | [`schema.json`](../.agents/skills/role-audit/schema.json) |
| [`rule-hygiene`](../.agents/skills/rule-hygiene/SKILL.md) | [Harness Engineering](https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html) | Turn deterministic rules into code validators and prune stale or duplicate prose rules | `defect-analyst`, `role-auditor` | process |

## 4. Why Every Role Runs in a Container (and Alternatives)

Running `implementer` and test suites in containers is obvious: generated code can crash, delete files, or try to cheat tests. Putting read-only roles like `planner` (Container 1) and `reviewer` (Container 3) in containers as well is a deliberate engineering trade-off for four reasons:

### Why Hard Isolation Applies to Every Role (Including Read-Only Roles)
1. **Kernel-enforced read-only, never prompt trust:** CLI agents (`agy`, `claude`) carry shell and file-edit tools. Telling a reviewer in prose "do not edit files" is only a suggestion; a helpful model still tries to "fix a small typo" during review. Kernel `:ro` mounts plus `--read-only` root FS make any write physically fail with `EROFS`.
2. **Hard holdout and secret invisibility:** Even a read-only `planner` or `reviewer` running directly on the host sits next to `.git` (which contains `holdout/main` refs and objects), `GH_TOKEN`, `~/.ssh`, and host environment variables. A `.git`-free, token-free container guarantees neither `planner` nor `reviewer` can peek at `holdout/main` and leak holdout hints into Plan JSON or PR comments.
3. **Zero session bleed across tickets:** Ephemeral containers (`--rm`, `--tmpfs /tmp`) guarantee zero leftover temp files, caches, or shell state carry over from Ticket #1 to Ticket #2.
4. **One uniform execution path (anti-rot):** Every role goes through the exact same `stage_workspace -> podman run -> destroy` path in `factory/src/factory/podman.py`. Maintaining a second "host-mode" runner for read-only roles adds branching logic that drifts over time and weakens isolation guarantees.

### Honest Trade-Offs and Alternatives

Containers add image maintenance and ~0.5 to 1.5 seconds of startup overhead per role. Depending on your threat model and platform needs, four concrete alternatives exist:

| Alternative | How It Works | Pros | Trade-Offs / What You Lose |
| --- | --- | --- | --- |
| **Rootless Podman for all roles** *(current choice)* | Every role runs in a hardened `--read-only --cap-drop=ALL` container on a `.git`-free snapshot | Strongest local/CI parity; zero `.git`/secret/holdout leaks; uniform code path; kernel `EROFS` for read-only roles | Requires Podman + two small Containerfiles; minor startup overhead per step |
| **1. Bubblewrap (`bwrap`) Linux namespaces** | Host mounts only allowed dirs via `bwrap --ro-bind` without container images | Instant startup (~10 ms); no images to build; still true kernel mount isolation | Linux-only (no macOS/Windows parity); inherits host libraries instead of pinned OS image |
| **2. Selective containers (writers only)** | Containers only for `implementer`, test authors, and Exit Gate; `planner` and `reviewer` run directly on host in CLI read-only mode | Slightly faster for planning and review; simpler debugging of read-only prompts | Relies on CLI sandbox flags instead of kernel mounts; must still stage `.git`-free dirs to hide `holdout/main`; two runner code paths |
| **3. MicroVMs (Firecracker / Kata)** | Full separate Linux kernel per agent run | Defends even against kernel exploits or hostile supply-chain packages | Much heavier host setup and tooling complexity for a single-machine factory |
| **4. Plain Git worktrees + CI guards (no OS sandbox)** | Agents run directly on host worktrees; `pr-gate.yml` and `CODEOWNERS` reject forbidden diffs afterward | Zero sandbox setup; works anywhere Git runs | Cannot stop read-leaks (`holdout/main`, `~/.ssh`, `GH_TOKEN`) or destructive local commands during execution |

> [!TIP]
> If container startup ever becomes a bottleneck on Linux, `factory/src/factory/podman.py` isolates all sandbox mechanics in one module, so swapping in `bwrap` (Alternative 1) for read-only roles is a contained, localized change.

## 5. How to Get Started (Empty Factory to First Release)

Follow these 9 steps in order when `specs/` and `product/` are empty. Every step explains **why** it exists and gives the exact command to run. Never skip Gate 1 or the factory selftest.

### Step 1: Verify Host and Build Container Images
**Why:** Confirm that Rootless Podman locks, `agy`, `claude`, `gh`, and `holdout/main` work before creating any product spec.
```bash
uv sync --directory factory
uv run --directory factory factory doctor
uv run --directory factory factory selftest
podman build -t localhost/tracewerk-agent:latest -f factory/containers/Containerfile.agent factory
podman build -t localhost/tracewerk-verify:latest -f factory/containers/Containerfile.verify factory
uv run --directory factory factory auth-agy   # one-time OAuth login into isolated container keyring
```
Confirm `factory doctor` is 7/7 OK and `factory selftest` is 8/8 PASS.

### Step 2: Configure GitHub Control Plane
**Why:** GitHub Issues, Milestones, Labels, and Actions act as the ticket tracker, Kanban board, and No-AI second verification line.
```bash
uv run --directory factory factory init-github
```
On GitHub: enable branch protection on `main` (require `pr-gate.yml` and `ci.yml`, allow auto-merge), create the `release-approval` environment with yourself as required reviewer, and create Milestone `baseline-1`.

### Step 3: Write High-Level Requirements (`specs/hlr.yaml`)
**Why:** High-level requirements define what the product must achieve from the human perspective. All detailed requirements and tests trace back to these IDs.

You have **two ways** to create `specs/hlr.yaml`:
1. **By hand:** Edit `specs/hlr.yaml` directly with a small set of durable `HLR-0001`, `HLR-0002`, ... entries.
2. **Co-authored interactively with `agy` (using `/grill-me`):** Start an interactive session to sharpen your raw product idea into crisp HLRs:
   ```bash
   agy -i "Help me draft specs/hlr.yaml using /grill-me. Interview me one question at a time about goals, target users, core capabilities, platforms, and non-goals for Tracewerk. Only write specs/hlr.yaml after I confirm."
   ```

> [!IMPORTANT]
> **Human ownership rule:** Using an interactive assistant to draft `specs/hlr.yaml` is fine, but **you** must review and commit the final file. No automated factory role (`factory run`) ever receives write access to `specs/hlr.yaml`.

### Step 4: Audit HLR Before Grilling
**Why:** Catching contradictions or vague wording in `specs/hlr.yaml` before detailed design saves hours of rework downstream.
```bash
uv run --directory factory factory run spec-auditor --skill review-hlr \
  --prompt "Audit specs/hlr.yaml and emit clarification findings."
```
Refine `specs/hlr.yaml` until `review-hlr` returns `status: "ok"`.

### Step 5: Grill and Produce Baseline 1 Specs (`specifier`)
**Why:** Calling `/grill-me` alone with no prompt does not tell the agent which files to read or produce. You must launch `specifier` with an explicit kickoff prompt so it walks all 9 design branches and then writes all 4 spec artifacts in the **same** continuous context.

Run the built-in convenience command (starts `agy` on `gemini-4-neon-xhigh` with the complete kickoff prompt):
```bash
uv run --directory factory factory grill
```
*(Use `factory grill --dry-run` to inspect the exact command, or paste this manual prompt into `agy` directly:)*
```text
Act as the `specifier` role (.agents/roles/specifier.md). Read specs/hlr.yaml and existing files in specs/.
Run the `grill-me` skill: interview me one question at a time with your recommended answer across all 9
design-tree branches. Do not edit any file until I confirm shared understanding. Then, in this same context,
populate specs/glossary.yaml, specs/adr/, specs/requirements.yaml (via `derive-requirements`), and
specs/spec.md (via `write-spec`), and run `uv run --directory factory factory validate`.
```

### Step 6: Second-Model Consistency Check and Gate 1 Freeze
**Why:** An independent model family (`claude` / `sonnet`) cross-checks everything `specifier` wrote so blind spots do not enter implementation.
```bash
uv run --directory factory factory run spec-auditor --skill consistency-check \
  --prompt "Cross-check all files in specs/ before Baseline 1 freeze."
```
Once `consistency-check` returns `status: "ok"` and you approve the specs, freeze Baseline 1:
```bash
uv run --directory factory factory gate entry --baseline baseline-1
uv run --directory factory factory gate ticket
```
Commit `specs/baseline.lock.json` and push to `main`. From this point on, `specs/` is read-only for implementers.

### Step 7: Slice Vertical Tickets and Write Blind Tests in Parallel
**Why:** Two separate reasons make this step critical before writing the first line of product code:
1. **Vertical slicing** breaks the baseline into small end-to-end slices (starting with a minimal tracer bullet) so `implementer` stays inside its smart context window and every ticket is independently testable.
2. **Blind test authoring** writes component tests (`tests/component/`) and holdout E2E tests (`holdout/main`) from `specs/` *before* any code exists in `product/`, proving the tests verify the contract rather than mirroring code bugs.

Run these 4 commands:
```bash
# 1. Generate vertical slice JSON from frozen specs/
uv run --directory factory factory run ticket-slicer --skill slice-tickets \
  --prompt "Slice frozen specs/ into vertical tracer-bullet tickets." > /tmp/slices.json

# 2. Convert validated slice JSON into GitHub Issues (add --dry-run to preview first)
uv run --directory factory factory create-issues --from /tmp/slices.json --milestone baseline-1

# 3. Author blind component tests in tests/component/ (cannot see product/)
uv run --directory factory factory run component-test-author --skill write-component-tests \
  --prompt "Write black-box component tests for all component-level REQ-IDs in specs/."

# 4. Author locked E2E holdout tests on orphan branch holdout/main (CLI manages temp worktree)
uv run --directory factory factory run holdout-test-author --skill write-holdout-tests \
  --prompt "Write locked E2E acceptance tests (>= 30% HLR-only) and update manifest.yaml."
```
Commit `tests/component/` to `main` and push both `main` and `holdout/main`.

### Step 8: Run the Inner Ticket Loop (Build Product Code)
**Why:** Building one ticket runs across **three separate containers with fresh context** to avoid context rot and self-review bias:
1. **`planner`** (`gemini-4-neon-high`) compacts codebase facts and writes a minimal file-exact test-first plan.
2. **`implementer`** (`gemini-4-hydrogen-high`, the fast, low-cost workhorse and the **only** role that writes `product/`) writes failing ticket tests first, implements the slice, and proves unit + component tests pass.
3. **`reviewer`** (`claude` / `sonnet`, independent vendor family) runs the two-stage PR review (Stage 1 spec compliance, Stage 2 code quality). On green, `factory ticket` posts a compact **Execution Journal** comment (models, elapsed times, attempts, changed files; zero logs in Git) to the PR and enables GitHub auto-merge into `main`. On red, findings loop back to `implementer` (max 3 identical strikes -> `gate:halt` label + comment on the issue).

Run one ticket end-to-end with one command (preview with `--dry-run` first):
```bash
uv run --directory factory factory ticket --issue 1 --dry-run
uv run --directory factory factory ticket --issue 1
```
*(Or run the 3 steps manually when you want to inspect each handoff:)*
```bash
uv run --directory factory factory run planner --skill plan-ticket --issue 1 --prompt "Plan issue #1."
uv run --directory factory factory run implementer --issue 1 --prompt "Implement issue #1 from plan."
uv run --directory factory factory run reviewer --skill review-pr --issue 1 --prompt "Review PR for issue #1."
```
Repeat for each ready ticket in `baseline-1` until all slice issues are `status:done`.

### Step 9: Exit Gate and Human Release (Gate 3 and Gate 4)
**Why:** Exit Gate is the only place where `main` and locked `holdout/main` meet (with `--network=none`), producing tamper-proof release evidence before you sign off.

Trigger `.github/workflows/release.yml` (`workflow_dispatch`) with `milestone: baseline-1` and `release_tag: v0.1.0`. GitHub runs Exit Gate, uploads the evidence bundle, pauses at `release-approval` for your sign-off, and publishes the GitHub Release.

## 6. Day-to-Day Operations

> [!IMPORTANT]
> **Where a Human Can Intervene Directly (Not Only via `hlr.yaml`)**
> You do **not** have to edit `specs/hlr.yaml` for every change. Choose the lowest level that matches your intent:
> - **High-level product goal or scope change:** Edit `specs/hlr.yaml` -> `specifier` -> `consistency-check` -> freeze `baseline-N+1`.
> - **Architecture or technology choice (ADR) without changing product goals:** Add a new `specs/adr/NNNN-*.md` (or supersede an accepted ADR via `supersedes: ADR-NNNN`; never edit an accepted ADR in place) -> update affected `specs/spec.md` / `specs/requirements.yaml` if needed -> `consistency-check` -> freeze `baseline-N+1`.
> - **Factory, test-floor, or style change only** (`factory/`, `.agents/`, `ratchet.json`, `roles.toml`): Edit directly on `main` via PR; **no** new product baseline is needed.
>
> *Rule of thumb:* Any change inside `specs/` intentionally breaks `specs/baseline.lock.json` (SHA-256) so `implementer` cannot run until `consistency-check` passes and you freeze `baseline-N+1`.

### Adding or Changing a Requirement
1. Update `specs/hlr.yaml` (by hand or interactively with `agy` + `/grill-me`).
2. Run `spec-auditor` (`review-hlr`), then `factory grill` (`specifier`) to update glossary, ADRs, derived requirements, and `specs/spec.md`.
3. Run `spec-auditor` (`consistency-check`) until `status: "ok"`.
4. Freeze the new baseline: `uv run --directory factory factory gate entry --baseline baseline-2` and create Milestone `baseline-2` on GitHub.
5. Run Step 7 (`ticket-slicer` + `create-issues` + blind test authors) for the delta, then run Step 8 (`factory ticket --issue <nr>`).

### Making an Architecture Decision (ADR Without Changing HLR)
Use this when you want to change a technical decision (for example, swapping a library, storage format, or module boundary) while `specs/hlr.yaml` stays unchanged:
1. Create `specs/adr/NNNN-short-slug.md` (max 60 lines). If replacing an accepted ADR, keep the old file intact and set `supersedes: ADR-MMMM` in the new ADR.
2. Update any affected contract lines in `specs/spec.md` or `specs/requirements.yaml`.
3. Run `uv run --directory factory factory validate` and `factory run spec-auditor --skill consistency-check --prompt "Verify specs/ after new ADR."`.
4. Freeze a new baseline (`factory gate entry --baseline baseline-N+1`) and open slice tickets for any required code migration.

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
   - `bugfix`: creates a slice ticket linked to the violated `REQ-NNNN` requiring a failing regression test first, then runs through `factory ticket --issue <nr>`.
   - `req-change`: routes into *Adding or Changing a Requirement* above to freeze a new baseline.
3. **Mandatory double fix before closing:** Run `defect-analyst` (`escape-analysis` + `rule-hygiene`). Record the error class in `factory/registry/error-classes.yaml`, log the lesson in `factory/registry/experiments.yaml`, and land the factory guard (new test pattern, validator, or pruned rule).

### Handling a HALT or Clarification Escalation
When an agent detects a spec contradiction or fails 3 times on the same finding, the loop stops and labels the issue `gate:halt` (or opens a `type:clarification` issue):
1. Read the cited files, IDs, and agent recommendation in the issue.
2. Write your decision into the issue (and freeze a new baseline if `specs/` changed).
3. Remove `gate:halt`, restore `status:open`, and re-run `factory ticket --issue <nr>`.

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

## 7. Core Principles and Anti-Rot Summary

- **Agent = Model + Harness:** Quality comes from deterministic guards (validators, container mounts, ratchet), not long prose prompts.
- **Conflict means HALT:** Precedence is `specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan.
- **Day-1 anti-rot checks:** Hard line caps (`AGENTS.md` <= 80, rules <= 50, roles <= 40, skills <= 150, ADRs <= 60), hyphen-only filenames, lossless 300 DPI title-free PNG diagrams, zero em-dashes, ratchet floors, mandatory double-fix escape analysis, and `factory selftest` (8/8 live verification).
