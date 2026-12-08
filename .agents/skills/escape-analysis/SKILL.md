---
name: escape-analysis
description: >-
  Perform root-cause escape analysis for every defect found after integration or
  release, classify error classes, and propose both product and factory fixes.
---

# Skill: Escape-Analyse & Fehlerklassen

## Leitregel
Jeder durchgerutschte Fehler wird **zweimal behoben**: im Produkt **und** in der Fabrik.

## Ablauf
1. Analysiere den bestätigten Defect und ordne exakt eine Primärursache zu:
   - `requirement` (Anforderung fehlte, war mehrdeutig oder widersprüchlich)
   - `test` (Testlücke in Unit-, Komponenten- oder Holdout-Tests)
   - `harness` (Validator, Ratchet, Linter, Pfadschutz oder Skill-Vertrag hat versagt)
   - `implementation` (Umsetzer + Reviewer haben Fehler durchgelassen)
2. Prüfe `factory/registry/error-classes.yaml`:
   - Passt eine bestehende Fehlerklasse (`EC-NNNN`) → Instanz zählen & Schärfung prüfen.
   - Neue Klasse → minimalen neuen Eintrag `EC-NNNN` anlegen.
3. Definiere **beide** Maßnahmen:
   - **Produkt-Fix:** Ticket (Bugfix + Regressionstest mit `REQ-ID`) oder Anforderungsänderung.
   - **Fabrik-Fix:** Konkreter neuer Testtyp, deterministischer Validator in `factory/` oder Regel-Korrektur (inkl. `rule-hygiene`).
4. Protokolliere die Lehre knapp in `factory/registry/experiments.yaml`.
