---
name: role-audit
description: >-
  Conduct a periodic multi-perspective audit (user, architecture, test, ops,
  anti-rot) and emit prioritized decision issues without modifying code.
---

# Skill: Periodische Fachrollen-Durchsicht

## 5 Prüf-Perspektiven (kurz & konkret)
1. **Nutzer:** Ergonomie, Verständlichkeit von Fehlermeldungen, echte Lücken gegen `specs/hlr.yaml`.
2. **Architektur:** Drift gegen `specs/adr/`, wachsende Kopplung, verletzte Modulgrenzen.
3. **Test:** Schwache Assertions, fehlende Randfälle, Mutations-Lücken, blinde Flecken.
4. **Betrieb:** Build-/Laufzeiten, Container-Sicherheit, Abhängigkeiten, Reproduzierbarkeit.
5. **Anti-Rot:** Unnötige Dateien, überlange Regeln/Skills, veraltete Registry-Einträge, tote Referenzen.

## Ausgabe
- Max. 5 priorisierte `audit-finding`-Einträge (nur echte Substanz, kein Kleinkram).
- Jeder Befund enthält: `perspective`, `severity`, `evidence` (Datei/Metrik), `proposed_decision`.
- **Keine Dateien ändern.**
