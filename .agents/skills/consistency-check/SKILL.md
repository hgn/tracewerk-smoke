---
name: consistency-check
description: >-
  Independently verify consistency across HLR, derived requirements, glossary,
  ADRs, and specs/spec.md using a second model before baseline freeze.
---

# Skill: Konsistenzprüfung (Zweitmodell)

## Prüfliste (alle 6 Punkte abarbeiten)
1. **Ableitungsvollständigkeit:** Jede `HLR-*` hat mindestens eine `REQ-*`; keine verwaiste `parent_id`.
2. **Spec-Abdeckung:** Jede `REQ-*` erscheint in `specs/spec.md` mit Testnaht.
3. **Widerspruchsfreiheit:** Keine Konflikte zwischen HLR, REQ, ADRs und Spec.
4. **Glossar-Reinheit:** Keine Undefinierten Fachbegriffe, keine `forbidden_aliases`.
5. **Prüfbarkeit:** Jede `REQ-*` ist atomar und messbar prüfbar (keine weichen Begriffe wie „schnell“, „einfach“, „benutzerfreundlich“).
6. **Offene Fragen:** Abschnitt „Offene Fragen“ in `specs/spec.md` ist leer.

## Harte Grenzen
- **Keine Dateien ändern.**
- **Keine Widersprüche selbst auflösen.**

## Ausgabe (`AgentRunResult`)
- `status: "ok"` nur bei 0 Befunden.
- Bei Befunden: `status: "changes_requested"` mit nummerierter Liste `{id, severity, location, rule, expected, actual}`.
