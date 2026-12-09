# AGENTS.md: Tracewerk Software Factory

Mandatory entry point for all agents. Short, strict, and machine-checked.

## Layout and Boundaries
- `specs/`: Contract (HLR, requirements, glossary, spec, ADRs, baseline lock). Read-only for implementers.
- `product/`: Application code and unit tests (writable for implementers).
- `tests/component/`: Independent black-box component tests (read-only for implementers, executable).
- `factory/`: Deterministic engine (`uv`), containers, config, registries.
- `.agents/`: Rules (`rules/`), role cards (`roles/`), skills (`skills/`).
- Branch `holdout/main`: Locked E2E acceptance tests (orphan branch, hidden from implementers).

## Conflict Precedence
`specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan.

On any contradiction: **stop immediately** (`HALT`) and open a `clarification` issue. Never resolve conflicts alone.

## Hard Rules
1. **Author != Verifier != Merger.** Never review your own code. Builder model family must differ from verifier and test-author model family.
2. **Fresh context per step.** State lives in files and GitHub, never in chat history.
3. **Ticket-level test-first.** Write failing ticket tests from acceptance criteria before writing code.
4. **Glossary discipline.** Use only terms defined in `specs/glossary.yaml`.
5. **Immutability.** Never edit accepted ADRs or frozen baselines. Supersede an ADR or freeze a new baseline.
6. **Zero rot.** No run logs or snapshots in Git. Obey all `.agents/` line caps, hyphenated filenames in factory paths, and plain English (~80% ASD-STE100).
7. **Targeted double fix.** Every escaped defect requires a product regression test and escape analysis; change the shared factory only when analysis proves a shared process or harness gap.

## Standard Commands
- Check project status: `uv run --directory factory factory status`
- Open HTML Mission Control: `uv run --directory factory factory dashboard --open`
- Show factory KPIs: `uv run --directory factory factory kpi`
- Validate factory: `uv run --directory factory factory validate`
- Run engine tests: `uv run --directory factory pytest`
- Run factory selftest: `uv run --directory factory factory selftest`
- Check host setup: `uv run --directory factory factory doctor`
- Check ratchet: `uv run --directory factory factory ratchet check`

## References
- Factory guide and decisions: `factory/README.md`, `factory/decisions.md`
- Rules, roles, and skills: `.agents/rules/`, `.agents/roles/`, `.agents/skills/`
