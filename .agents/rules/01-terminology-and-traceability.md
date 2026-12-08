---
description: Verbindliche Glossar-Treue und durchgängige Anforderungs-Traceability.
---

# Regel: Glossar & Traceability

1. **Glossar-Pflicht:** Ausschließlich definierte Begriffe aus `specs/glossary.yaml` in Anforderungen, Spec, Tickets, Code-Bezeichnern und Tests verwenden.
2. **Keine verbotenen Aliase:** Begriffe unter `forbidden_aliases` sind tabu (CI schlägt fehl).
3. **Anforderungs-IDs:** Jede abgeleitete Anforderung nennt `parent_id` aus `specs/hlr.yaml`. Jedes Ticket und jeder Test referenziert mindestens eine gültige `req_id` aus `specs/requirements.yaml` (oder `hlr.yaml`).
4. **Kein Code ohne Bezug:** Keine Änderung in `product/` ohne Ticket und zugeordnete `req_id`.
5. **Laserscharfe Texte:** Keine Füllwörter, keine doppelten Wahrheiten, harte Zeilenlimits einhalten.
