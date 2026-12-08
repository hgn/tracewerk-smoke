# AGENTS.md — Tracewerk Software Factory

Verbindlicher Einstieg für alle Agenten. Kurz, strikt, maschinenprüfbar.

## Struktur & Grenzen
- `specs/` — Vertrag (HLR, abg. Req, Glossar, Spec, ADRs, Baseline-Lock). Für Umsetzer `:ro`.
- `product/` — Produktcode + Unit-Tests (Umsetzer `:rw`).
- `tests/component/` — Unabhängige Komponententests (Umsetzer `:ro`, ausführbar).
- `factory/` — Deterministische Engine (`uv`), Container, Config, Register.
- `.agents/` — Regeln (`rules/`), Rollen (`roles/`), Skills (`skills/`).
- Branch `holdout/main` — Gesperrte Abnahmetests (Orphan-Branch, für Umsetzer unsichtbar).

## Rangfolge bei Widersprüchen
`specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan.

Bei jedem Widerspruch: **sofort anhalten** (`HALT`) und `clarification`-Issue anlegen. Kein Agent löst Widersprüche selbst auf.

## Harte Regeln
1. **Autor ≠ Prüfer ≠ Merger.** Niemand prüft eigenen Code; Umsetzer-Modell ≠ Prüfer-/Test-Modell.
2. **Frischer Kontext je Schritt.** Zustand lebt in Dateien und GitHub, nie im Chat-Verlauf.
3. **Ticket-Level Test-First.** Erst fehlschlagende Ticket-Tests aus Abnahmekriterien, dann Code.
4. **Glossar-Treue.** Ausschließlich Begriffe aus `specs/glossary.yaml` nutzen.
5. **Unveränderlichkeit.** Angenommene ADRs und eingefrorene Baselines nie ändern (nur ersetzen/neue Baseline).
6. **Kein Daten-Rot.** Keine Logs/Snapshots in Git; harte Zeilenlimits gelten für alle `.agents/`-Dateien.
7. **Doppelter Fix.** Jeder Defect erfordert Escape-Analyse + Fix in Produkt **und** Fabrik.

## Standard-Kommandos
- Factory prüfen: `uv run --directory factory factory validate`
- Factory-Tests: `uv run --directory factory pytest`
- Factory-TÜV: `uv run --directory factory factory selftest`
- Umgebung prüfen: `uv run --directory factory factory doctor`
- Ratchet prüfen: `uv run --directory factory factory ratchet check`

## Weiterführend
- Architektur & Entscheidungen: `factory/architecture.md`, `factory/decisions.md`
- Rollen & Skills: `.agents/roles/`, `.agents/skills/`
