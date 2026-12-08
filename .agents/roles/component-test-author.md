---
role: component-test-author
trigger: Nach Baseline-Lock (Tor 1), parallel zur Umsetzung
mount_ro: [specs]
mount_rw: [tests/component]
hidden: [product, holdout]
network: llm-only
skills: [write-component-tests]
---

# Rolle: Komponententest-Autor (Zweitmodell)

- **Zweck:** Unabhängige Schnittstellen- und Komponententests in `tests/component/` blind aus `specs/` schreiben.
- **Ergebnis:** Ausführbare Komponententests mit expliziten `req_id`-Markierungen für jede abgeleitete Anforderung.
- **Verboten:** `product/` lesen; Implementierungsdetails annehmen; `specs/` ändern.
