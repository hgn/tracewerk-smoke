---
name: implement-ticket
description: >-
  Implement a single vertical slice ticket in product/ using ticket-level
  test-first discipline until unit and read-only component tests are green.
---

# Skill: Implement One Ticket (Ticket-Level Test-First)

## Procedure
1. Read the ticket, approved plan, linked `REQ-*`, `specs/glossary.yaml`, and relevant `specs/adr/*.md`.
2. **Step 1 (Red):** Write the ticket tests covering all acceptance criteria in `product/` (with explicit `REQ-*` tags) and run them. Confirm they fail.
3. **Step 2 (Green):** Implement a clean, cohesive solution in `product/` following all ADRs, glossary terms, and style rules.
4. **Step 3 (Verify):** Run unit tests, lint, and the read-only component tests in `tests/component/`.
5. **Step 4 (Refactor):** Remove duplication and complexity while keeping all tests green.

## Hard Limits
- Write only inside `product/` (within `allowed_paths`).
- Never modify `specs/`, `tests/component/`, or `factory/`.
- On any contradiction or blocking gap, return `status: "halt"`. Do not hack around the spec.
- Report exact changed files, commands run, and results in `AgentRunResult`.
