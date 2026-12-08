---
name: implement-ticket
description: >-
  Implement a single vertical slice ticket in product/ using ticket-level
  test-first discipline until unit and read-only component tests are green.
---

# Skill: Ticket umsetzen (Ticket-Level Test-First)

## Ablauf
1. Lies Ticket, Plan, referenzierte `REQ-*`, `specs/glossary.yaml` und relevante `specs/adr/*.md`.
2. **Schritt 1 (Rot):** Schreibe zuerst die Ticket-Tests für die Abnahmekriterien in `product/` (mit expliziten `REQ-*`-Markierungen) und führe sie aus → sie müssen **rot** sein.
3. **Schritt 2 (Grün):** Implementiere die saubere, zusammenhängende Lösung in `product/` entlang der ADRs und des Glossars.
4. **Schritt 3 (Prüfen):** Führe alle Unit-Tests, Typ-Checks, Linter und die `:ro`-Komponententests in `tests/component/` aus.
5. **Schritt 4 (Refactor):** Bereinige Duplikation/Komplexität bei grünen Tests.

## Harte Grenzen
- Schreibe **ausschließlich** in `product/` (innerhalb `allowed_paths`).
- Ändere niemals `specs/`, `tests/component/` oder `factory/`.
- Bei Widerspruch oder blockierendem Fehler: sofort `status: "halt"` (keine Workarounds gegen die Spec).
- Übergabe-JSON nennt exakte geänderte Dateien, ausgeführte Kommandos und Testergebnisse.
