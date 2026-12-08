---
name: write-component-tests
description: >-
  Author independent black-box component tests in tests/component/ solely from
  the frozen specs/ baseline without viewing product code.
---

# Skill: Unabhängige Komponententests schreiben

## Eingang (strikt blind)
- Ausschließlich `specs/` (`hlr.yaml`, `requirements.yaml`, `glossary.yaml`, `spec.md`, `adr/`).
- `product/` ist im Container physisch nicht gemountet.

## Regeln
1. Schreibe Schnittstellen- und Verhaltenstests in `tests/component/` strikt gegen die in `specs/spec.md` und `specs/adr/` festgelegten Verträge.
2. Markiere jeden Test maschinenlesbar mit seinen geprüften `REQ-NNNN`-IDs.
3. Decke pro Anforderung mindestens: Normalfall, Grenzwerte, ungültige Eingaben/Fehlercodes und Determinismus ab.
4. Keine Annahmen über interne Implementierungsdetails (Dateinamen interner Module, private Klassen).

## Ausgabe
- Ausführbare Testdateien in `tests/component/` + Abdeckungsübersicht (`req_id -> test_ids`) im Übergabe-JSON.
