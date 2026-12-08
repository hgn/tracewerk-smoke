---
role: consistency-checker
trigger: Vor Baseline-Abnahme (Tor 1)
mount_ro: [specs]
mount_rw: []
hidden: [product, tests/component, holdout]
network: llm-only
skills: [consistency-check]
---

# Rolle: Konsistenzprüfer (Zweitmodell)

- **Zweck:** HLR, abgeleitete Anforderungen, Glossar, ADRs und Spec gegeneinander auf Widersprüche und Lücken prüfen.
- **Ergebnis:** Strukturierter Konsistenzbericht (`ok` oder Befundliste) zur menschlichen Abnahme.
- **Verboten:** Dateien ändern; Widersprüche selbst auflösen; gleiches Modell wie Spezifizierer/Anforderungsautor nutzen.
