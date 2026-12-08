# Factory Decisions

Append-only log of factory architecture decisions.
Format: Decision, Rationale (including deviations from early drafts), and Consequence.

## FD-001: Production Long-Term Factory Without Simulation Role
- **Decision:** Build a permanent AAA factory for Tracewerk with no fictional game-master role. One human controls all human gates while keeping role boundaries ready for a larger team. An optional exploratory QA agent tests release candidates.
- **Why:** Early drafts included a game-master role for a workshop trial. In a real product repo, simulation artifacts only create data rot.
- **Consequence:** Defects come from real users, CI regressions, or exploratory QA.

## FD-002: Single GitHub Repository Plus Orphan `holdout/main` Branch
- **Decision:** Keep all artifacts in one repo (`hgn/tracewerk`). Place locked acceptance tests on an orphan branch `holdout/main` with no shared commit history with `main`.
- **Why:** Multi-repo setups split issues, PRs, and CI. One repo keeps governance simple.
- **Consequence:** Agent containers never see `.git` or `GH_TOKEN`. The host orchestrator syncs verified diffs outside the container.

## FD-003: Rootless Podman Isolation
- **Decision:** Run every agent step and exit-gate check inside a hardened Rootless Podman container with strict per-role mounts (`:ro`, `:rw`, or omitted).
- **Why:** Kernel mount boundaries prevent test cheating. Rootless Podman needs no root daemon and matches CI.
- **Consequence:** Host requires `podman` (`factory doctor` checks it; `factory selftest` proves locks live).

## FD-004: `agy` Primary CLI Plus Minimal `AgentAdapter`
- **Decision:** Use Antigravity CLI (`agy`) as the main runner because it natively supports both Gemini 4 and Claude 5.5 plus `--json-schema`. Keep a thin `AgentAdapter` for optional `claude` or `codex` checks.
- **Why:** Avoids multi-CLI glue rot while keeping true cross-vendor model independence.
- **Consequence:** `.agents/` is the single skill and rule source. Model routing lives in `factory/config/roles.toml`.

## FD-005: GitHub Control Plane Instead of Local `feature_list.json`
- **Decision:** Use GitHub Issues (YAML forms), Milestones, Labels, Projects v2, and PRs as the single source of truth for tickets and board state. Export immutable `feature_list.json` snapshots only to GitHub Release Artifacts.
- **Why:** Maintaining both local JSON lists and GitHub issues causes drift and repo bloat.
- **Consequence:** No growing log or snapshot directories inside Git.

## FD-006: Semi-Autonomous Operation (Auto-Merge per Ticket)
- **Decision:** Auto-merge green tickets into `main` after deterministic CI, component tests, path guard, and independent second-model review pass. Keep human gates at Baseline Freeze, Release Approval, and 3-Strikes Escalation.
- **Why:** Manual merging of every small slice does not scale. Human attention belongs on intent, baselines, escalations, and releases.
- **Consequence:** Branch protection and second-model review are mandatory.

## FD-007: Ticket-Level Test-First Instead of Rigid Micro-TDD
- **Decision:** Implementers write failing ticket tests for all acceptance criteria first, then build a clean solution until unit and read-only component tests pass, backed by mutation testing.
- **Why:** 2026 evaluations show rigid micro-TDD inside autonomous loops uses 3 to 8x more tokens and often yields fragmented local designs.
- **Consequence:** Better architecture coherence while preserving hard test-first verification.

## FD-008: Python CLI (`uv`), 6-Folder Layout, and Plain English STE
- **Decision:** Build the deterministic engine as a tested Python CLI (`factory/`). Limit the repo root to 6 folders (`specs/adr/` instead of a loose `docs/`). Write all repo content in plain English (~80% ASD-STE100), use hyphenated filenames only, forbid em-dashes, and enforce hard CI line caps.
- **Why:** Prevents prose bloat, naming inconsistency, and untested shell script sprawl.
- **Consequence:** `factory validate` fails CI on any style, filename, schema, or line-cap violation.

## FD-009: Consolidated 11 Roles, 21 Bulletproof Skills, and 300 DPI Title-Free PNGs
- **Decision:** Consolidate 13 roles into 11 sharper roles (`specifier` owns all `specs/` authoring, `spec-auditor` owns HLR and consistency audits, `defect-analyst` owns triage and escape analysis). Add 6 practitioner skills (`review-hlr`, `research-codebase`, `systematic-debugging`, `verification-before-completion`, `triage-defect`, `mutation-audit`), upgrade `review-pr` to strict two-stage review, add `schema.json` contracts for `agy --json-schema`, and enforce lossless 300 DPI title-free PNG diagrams.
- **Why:** Eliminates role overlap and skill-less roles, closes debugging/verification/mutation gaps identified against Pocock, Superpowers, Horthy, StrongDM, and Meta, and ensures print-ready diagrams without redundant embedded titles.
- **Consequence:** `factory validate` enforces zero orphan skills, zero skill-less roles, valid `schema.json` files, and PNG-only assets in `factory/assets/`.

## FD-010: Low-Cost Workhorse (`hydrogen-high`) and Gemini + Claude Code Routing
- **Decision:** Run high-volume builder roles (`implementer`, `ticket-slicer`, `exploratory-qa`) on `agy` / `gemini-4-hydrogen-high`, keep `gemini-4-neon` for high-leverage spec and planning (`specifier` on `neon-xhigh`, `planner` on `neon-high`), and route all independent verifier, blind-test, defect, and audit roles to the Claude Code CLI (`claude` / `sonnet`). Use zero Codex models.
- **Why:** Small vertical slices guarded by ticket tests, blind component tests, and an independent reviewer do not need a heavy tier for `implementer`. Calling `claude -p --model sonnet` directly uses the existing 20 EUR Claude Code subscription efficiently (avoiding fast Opus quota drain) while keeping true cross-vendor independence (Google Gemini 4 vs Anthropic Claude).
- **Consequence:** `ClaudeAdapter` passes `--no-session-persistence`, `--effort`, and `--json-schema`; `factory doctor` checks `agy` and `claude`; `factory validate` continues to enforce strict cross-family `distinct_pairs`.
