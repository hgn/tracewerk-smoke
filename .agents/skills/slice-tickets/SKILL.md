---
name: slice-tickets
description: >-
  Decompose a frozen baseline specification into vertical, independently
  testable GitHub slice tickets with requirement IDs and dependencies.
---

# Skill: Vertikale Tickets schneiden

## Voraussetzung
- `specs/baseline.lock.json` existiert und `factory gate ticket` ist grün (keine offenen Fragen).

## Regeln
1. **Vertikale Schnitte:** Jedes Ticket liefert ein durchgehend testbares Fähigkeitsstück (keine isolierten „nur DB“-/„nur UI“-Horizontalschichten).
2. **Klein & atomar:** Ein Ticket passt sauber in einen einzelnen frischen Agenten-Kontext.
3. **100 % Abdeckung:** Jede `REQ-*` aus `specs/requirements.yaml` ist mindestens einem Ticket zugeordnet.
4. **Abhängigkeitsgraph (DAG):** Explizite `depends_on`-Kanten, garantiert zyklenfrei.
5. **Pfad-Grenzen:** Jedes Ticket benennt `allowed_paths` innerhalb von `product/`.

## Ausgabe je Ticket (JSON für GitHub-Issue-Erstellung)
- `slug`, `title`, `req_ids` (nicht leer), `depends_on`, `acceptance_criteria` (testbar), `test_seam`, `allowed_paths`.
