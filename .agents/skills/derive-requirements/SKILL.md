---
name: derive-requirements
description: >-
  Derive atomic, testable requirements in specs/requirements.yaml from HLR,
  grilling outcomes, glossary, and ADRs.
---

# Skill: Anforderungen ableiten

## Eingang
- `specs/hlr.yaml`, `specs/glossary.yaml`, `specs/adr/*.md`, Grilling-Ergebnisse.

## Regeln je Anforderung (`REQ-NNNN`)
1. **Atomar:** Genau eine Aussage pro ID.
2. **Rückführbar:** Jede Anforderung trägt eine gültige `parent_id` aus `specs/hlr.yaml`.
3. **Prüfbar:** Konkretes Akzeptanzkriterium; bei Leistung/Mengen zwingend messbare Zahl.
4. **Glossar-konform:** Nur Begriffe aus `specs/glossary.yaml`; keine `forbidden_aliases`.
5. **Vollständig:** Jede HLR wird durch mindestens eine abgeleitete Anforderung verfeinert.
6. **Unveränderlich:** `specs/hlr.yaml` nicht anfassen. Bei HLR-Widerspruch sofort `HALT`.

## Format (`specs/requirements.yaml`)
```yaml
requirements:
  - id: REQ-0001
    parent_id: HLR-0001
    title: <knapper Titel>
    statement: <eindeutige Muss-Aussage>
    verification: unit | component | acceptance
    criterion: <messbares Prüfkriterium>
```

## Prüfung
- `uv run --directory factory factory validate` muss grün sein.
