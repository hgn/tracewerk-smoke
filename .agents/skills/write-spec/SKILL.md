---
name: write-spec
description: >-
  Write or update the concise living specification in specs/spec.md linking
  user flows, requirement IDs, ADRs, and test seams.
---

# Skill: Spezifikation schreiben

## Eingang
- `specs/hlr.yaml`, `specs/requirements.yaml`, `specs/glossary.yaml`, `specs/adr/*.md`.

## Pflicht-Abschnitte in `specs/spec.md`
1. **Problem & Ziel** (max. 10 Zeilen)
2. **Abläufe aus Nutzersicht** (nummeriert, jeder Ablauf nennt seine `REQ-NNNN`-IDs)
3. **Schnittstellen & Datenverträge** (exakte Formate, Fehlercodes, Randfälle)
4. **Architekturbezug** (Verweis auf `ADR-NNNN`, keine Duplikation von ADR-Text)
5. **Testnähte & Verifikationsplan** (Unit vs. Component vs. Holdout-Acceptance)
6. **Nicht-Ziele** (explizite Ausschlüsse)
7. **Offene Fragen** (muss vor Tor 2 / Ticket-Erstellung **leer** sein!)

## Regeln
- Ausschließlich Begriffe aus `specs/glossary.yaml`.
- Jede `REQ-NNNN` aus `specs/requirements.yaml` muss in `specs/spec.md` referenziert sein.
- Knapp und präzise — kein Marketingtext, keine Wiederholung von Code-Details.

## Prüfung
- `uv run --directory factory factory validate` muss grün sein.
