---
name: plan-ticket
description: >-
  Produce a minimal, file-exact implementation and test-first plan for a single
  ticket in a fresh context before any production code is written.
---

# Skill: Ticket planen (frischer Kontext)

## Ablauf
1. Lies das Ticket (Issue-Body), die referenzierten `REQ-*` in `specs/requirements.yaml`, relevante `specs/adr/*.md`, `specs/glossary.yaml` und die betroffenen Stellen in `product/`.
2. Prüfe auf Widersprüche entlang der Rangfolge. Bei jedem Widerspruch sofort `status: "halt"` + `clarification`.
3. Entwirf einen knappen Plan:
   - **Ticket-Tests zuerst:** Exakte Testdateien & Testfälle (mit `REQ-*`-Bezug), die vor der Umsetzung rot laufen müssen.
   - **Änderungen in `product/`:** Exakte Dateipfade, Schnittstellen, Invarianten.
   - **Verifikation:** Exakte Test-, Typ-, Lint- und Komponententest-Kommandos.
   - **Grenzen:** Nichts außerhalb des Ticket-Scopes planen.

## Harte Grenzen
- Keine Dateien in `product/` ändern.
- Keine Spekulation über gesperrte Holdout-Tests.
