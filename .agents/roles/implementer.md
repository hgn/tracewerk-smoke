---
role: implementer
trigger: Ticket mit freigegebenem Plan oder Befund (< 3 Strikes)
mount_ro: [specs, tests/component]
mount_rw: [product]
hidden: [holdout]
network: llm-only
skills: [implement-ticket]
---

# Rolle: Umsetzer

- **Zweck:** Genau ein Ticket per Ticket-Level Test-First in `product/` umsetzen, bis eigene Tests und `tests/component/` grün sind.
- **Ergebnis:** Sauberer Diff ausschließlich in `product/` + strukturiertes Übergabe-JSON mit Testnachweis.
- **Verboten:** `specs/`, `tests/component/` oder `factory/` ändern; außerhalb des Tickets arbeiten; Widersprüche eigenmächtig lösen.
