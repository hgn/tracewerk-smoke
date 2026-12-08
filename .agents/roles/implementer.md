---
role: implementer
trigger: Ticket with approved plan or review findings (< 3 strikes)
mount_ro: [specs, tests/component]
mount_rw: [product]
hidden: [holdout]
network: llm-only
skills: [implement-ticket]
---

# Role: Implementer

- **Purpose:** Implement one ticket in `product/` using ticket-level test-first until unit and `tests/component/` suites pass.
- **Output:** Clean diff inside `product/` only plus structured handoff JSON with test evidence.
- **Forbidden:** Edit `specs/`, `tests/component/`, or `factory/`; work outside ticket scope; resolve conflicts alone.
