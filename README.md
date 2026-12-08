# Tracewerk

Agentische Software-Fabrik und zukünftige Codebasis für **Tracewerk** (modernes, plattformübergreifendes Traceability-Werkzeug).

## Leitprinzip
Erst die autarke, rot-freie Software-Fabrik bauen und abnehmen (`factory selftest`), dann das Produkt über Spezifikation, vertikale Tickets und unabhängige Verifikation entwickeln.

## Layout
- `.agents/` — Regeln, Rollenkarten, progressive Skills (`agentskills.io`).
- `.github/` — Issue Forms, Projects-Leitstand, deterministische CI/Gates (ohne KI).
- `specs/` — Verbindlicher Vertrag (HLR, Requirements, Glossar, Spec, ADRs, Baseline-Lock).
- `factory/` — Python-CLI (`uv`), Rootless-Podman-Isolation, Validatoren, Ratchet, Register.
- `product/` — Produktcode + Unit-Tests (erst nach Factory-Abnahme befüllt).
- `tests/component/` — Unabhängige Komponententests.
- Branch `holdout/main` — Gesperrte E2E-Abnahmetests (Orphan-Branch).

## Schnellstart
```bash
uv sync --directory factory
uv run --directory factory factory doctor
uv run --directory factory factory validate
uv run --directory factory factory selftest
```

Siehe [AGENTS.md](AGENTS.md), [factory/architecture.md](factory/architecture.md) und [factory/decisions.md](factory/decisions.md).
