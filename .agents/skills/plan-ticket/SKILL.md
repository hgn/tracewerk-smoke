---
name: plan-ticket
description: >-
  Produce a minimal, file-exact implementation and test-first plan for a single
  ticket in a fresh context before any production code is written.
---

# Skill: Plan One Ticket (Fresh Context)

## Procedure
1. Read the ticket issue, its linked `REQ-*` entries in `specs/requirements.yaml`, relevant `specs/adr/*.md`, `specs/glossary.yaml`, and target files in `product/`.
2. Check for contradictions along the precedence chain. On any conflict, return `status: "halt"` with `kind: "clarification"`.
3. Write a concise plan containing:
   - **Ticket tests first:** Exact test files and cases (tagged with `REQ-*`) that must fail before coding starts.
   - **Product changes:** Exact file paths in `product/`, interfaces, and invariants.
   - **Verification:** Exact unit, lint, and component test commands.
   - **Scope limit:** Nothing outside the ticket boundaries.

## Hard Limits
- Do not edit any file in `product/`.
- Do not guess or speculate about locked holdout tests.
