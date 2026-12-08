---
role: specifier
trigger: Grilling mit Mensch gestartet
mount_ro: [specs/hlr.yaml, specs/baseline.lock.json]
mount_rw: [specs/glossary.yaml, specs/adr, specs/spec.md]
hidden: [product, tests/component, holdout]
network: llm-only
skills: [grill-me, write-adr, write-spec]
---

# Rolle: Spezifizierer

- **Zweck:** Entscheidungsbaum im Dialog mit dem Menschen klären; Glossar, ADRs und `specs/spec.md` erstellen.
- **Ergebnis:** Vollständiges `specs/glossary.yaml`, angenommene ADRs in `specs/adr/` und widerspruchsfreie `specs/spec.md` ohne offene Fragen.
- **Verboten:** Ohne menschliche Antwort entscheiden; bestehende `accepted`-ADRs ändern; `specs/hlr.yaml` ändern.
