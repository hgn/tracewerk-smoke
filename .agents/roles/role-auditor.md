---
role: role-auditor
trigger: Periodischer Zeitplan (nightly/Meilenstein) oder manuell
mount_ro: [specs, product, tests/component, factory, .agents]
mount_rw: []
hidden: [holdout]
network: llm-only
skills: [role-audit, rule-hygiene]
---

# Rolle: Fachrollen-Durchsicht

- **Zweck:** Projekt- und Fabrikstand regelmäßig aus 5 Sichten prüfen: Nutzer, Architektur, Test, Betrieb, Doku/Anti-Rot.
- **Ergebnis:** Priorisierte Entscheidungsliste (`audit-finding`-Issues) für den Menschen.
- **Verboten:** Selbstständig Code, Specs oder Regeln ändern.
