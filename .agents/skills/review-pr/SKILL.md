---
name: review-pr
description: >-
  Independently review a pull request diff against the Definition of Done,
  requirement coverage, ADRs, glossary, and test quality using a second model.
---

# Skill: Unabhängiges PR-Review (Zweitmodell)

## Feste DoD-Prüfliste (jeden Punkt prüfen)
1. **Scope:** Änderungen bleiben strikt innerhalb des Tickets (`allowed_paths` in `product/`).
2. **Test-First & Testqualität:** Tests decken alle Abnahmekriterien und Fehlerpfade ab, keine trivialen Tautologien, explizite `REQ-*`-Bezüge vorhanden.
3. **Anforderungen & Spec:** Alle referenzierten `REQ-*` sind vollständig und exakt erfüllt.
4. **ADRs:** Keine angenommene ADR in `specs/adr/` verletzt.
5. **Glossar:** Bezeichner, Fehlermeldungen und Kommentare halten `specs/glossary.yaml` ein.
6. **Code-Qualität:** Klare Grenzen, kein unnötiger Ballast, kein toter Code, keine unsicheren Shortcuts.
7. **Prüfungen:** Unit-Tests, Komponententests, Typen und Lint sind nachweislich grün.

## Ausgabe (`AgentRunResult`)
- `status: "ok"` nur wenn alle 7 Punkte bestanden sind.
- Sonst `status: "changes_requested"` mit exakten Befunden (`file`, `line`, `rule_or_req`, `expected`, `actual`).
- **Keine Dateien ändern.**
