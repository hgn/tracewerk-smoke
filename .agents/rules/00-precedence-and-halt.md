---
description: Verbindliche Rangfolge bei Widersprüchen und sofortiges Halt-Gebot.
---

# Regel: Rangfolge & Halt

1. **Rangfolge (höchste zuerst):**
   `specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan.
2. **Kein eigenmächtiges Auflösen:** Bei jedem Widerspruch zwischen zwei Ebenen sofort anhalten.
3. **Aktion bei Widerspruch:** Ergebnis mit `status: "halt"` und `kind: "clarification"` ausgeben (betroffene Dateien, Zeilen/IDs, konkreter Vorschlag).
4. **Eskalation:** Scheitert eine Aufgabe 3× am selben Befund, bricht die Schleife mit `gate:halt` ab.
5. **Unveränderlichkeit:** Angenommene ADRs (`status: accepted`) und gesperrte Baselines (`specs/baseline.lock.json`) niemals bearbeiten.
