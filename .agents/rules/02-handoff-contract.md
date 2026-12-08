---
description: Feste Nachrichtenformate für Übergaben, Befunde, Klärungen und Halt-Meldungen.
---

# Regel: Übergabe- & Nachrichtenvertrag

Jede Agenten-Übergabe folgt dem strikten JSON-Schema (`AgentRunResult`) und – bei GitHub-Kommentaren – dem festen Kopf:

`Absender an Empfänger: <Art> <Bezug>`

Erlaubte `<Art>`: `Auftrag` | `Übergabe` | `Befund` | `Klärungsfrage` | `Halt`.

Pflichtfelder je Nachricht:
- **Bezug:** Issue-/PR-Nummer und betroffene `req_ids`.
- **Status:** `ok` | `changes_requested` | `halt`.
- **Artefakte:** Exakte Dateipfade (keine Prosa-Zusammenfassungen langer Logs).
- **Befunde / Offene Punkte:** Nummerierte Liste mit Datei, Regel/Req-ID, Ist, Soll.
- **Kein Beschönigen:** Ungeprüfte oder fehlgeschlagene Checks immer als rot melden.
