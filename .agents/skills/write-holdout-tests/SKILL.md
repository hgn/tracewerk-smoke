---
name: write-holdout-tests
description: >-
  Author isolated end-to-end acceptance (holdout) tests on the holdout/main
  orphan branch solely from specs/ without viewing product or component tests.
---

# Skill: Gesperrte Abnahmetests (Holdout) schreiben

## Eingang (strikt isoliert)
- Ausschließlich `specs/` (`:ro`) und `holdout/` (`:rw` auf Orphan-Branch `holdout/main`).
- Weder `product/` noch `tests/component/` sind sichtbar.

## Regeln
1. Teste ausschließlich über die öffentliche Benutzerschnittstelle (CLI/API/Dateien) aus Nutzersicht.
2. Leite mindestens 30 % der Szenarien **direkt aus `specs/hlr.yaml`** ab (unabhängig von Detail-Formulierungen in `requirements.yaml`).
3. Pflege `holdout/manifest.yaml` exakt mit `test_id`, `req_ids`, `hlr_only: true|false` und `description`.
4. Schreibe präzise, aussagekräftige Fehlerbeschreibungen des *beobachteten Verhaltens* (diese werden am Ausgangstor gefiltert zurückgemeldet, ohne Testcode preiszugeben).
