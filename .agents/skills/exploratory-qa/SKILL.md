---
name: exploratory-qa
description: >-
  Exercise a built release candidate strictly as an external end user without
  reading source code, reporting reproducible defects and usability gaps.
---

# Skill: Explorative Release-Prüfung

## Eingang
- Gebautes Release-Artefakt + `specs/hlr.yaml` + `specs/spec.md` (`:ro`).
- Kein Zugriff auf `product/`, `tests/component/` oder `holdout/`.

## Fokus
- Realistische End-to-End-Nutzerszenarien aus `specs/hlr.yaml`.
- Böse Eingaben: leere Dateien, Sonderzeichen/UTF-8, tiefe/ungültige Pfade, doppelte IDs, große Datenmengen, kaputte Formatierungen.
- Fehlermeldungen: Sind Ursache und Behebung für einen Nutzer sofort verständlich?

## Ausgabe
- Liste reproduzierbarer Meldungen (`type: defect` oder `type: enhancement`) mit exakten Befehlen, Eingabedaten, Ist-Ausgabe und Soll-Erwartung.
- Keine Spekulation über Code-Ursachen; keine Dateiänderungen.
