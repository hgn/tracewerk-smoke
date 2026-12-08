# Tracewerk

Agentic software factory and future codebase for **Tracewerk**, a modern cross-platform traceability tool.

## Core Principle
Build and verify the self-sustaining software factory first (`factory selftest`). Start product specifications, vertical slice tickets, and implementation only after the factory passes all checks.

## Layout
- `.agents/`: Rules, role cards, and progressive skills (`agentskills.io`).
- `.github/`: Issue forms, Projects v2 control board, and deterministic CI gates (no AI).
- `specs/`: Binding contract (HLR, derived requirements, glossary, spec, ADRs, baseline lock).
- `factory/`: Python CLI engine (`uv`), Rootless Podman isolation, validators, ratchet, registries.
- `product/`: Product code and unit tests (populated after factory sign-off).
- `tests/component/`: Independent black-box component tests.
- Branch `holdout/main`: Locked E2E acceptance tests (orphan branch).

## Quick Start
```bash
uv sync --directory factory
uv run --directory factory factory doctor
uv run --directory factory factory validate
uv run --directory factory factory selftest
```

See [AGENTS.md](AGENTS.md), [factory/architecture.md](factory/architecture.md), and [factory/decisions.md](factory/decisions.md).
