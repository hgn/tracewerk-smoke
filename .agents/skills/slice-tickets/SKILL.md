---
name: slice-tickets
description: >-
  Decompose a frozen baseline specification into vertical, independently
  testable GitHub slice tickets with requirement IDs and dependencies.
---

# Skill: Slice Vertical Tickets

## Precondition
- `specs/baseline.lock.json` exists and `factory gate ticket` passes (zero open questions).

## Rules
1. **Vertical slices:** Each ticket delivers one end-to-end testable capability (never isolated horizontal layer-only tickets).
2. **Small and atomic:** Each ticket fits cleanly in one fresh agent context.
3. **100% coverage:** Every `REQ-*` in `specs/requirements.yaml` maps to at least one ticket.
4. **Acyclic graph (DAG):** State explicit `depends_on` edges with no cycles.
5. **Path scope:** Each ticket lists exact `allowed_paths` inside `product/`.

## Output per Ticket (JSON for GitHub issue creation)
- `slug`, `title`, `req_ids` (non-empty), `depends_on`, `acceptance_criteria` (testable), `test_seam`, `allowed_paths`.
