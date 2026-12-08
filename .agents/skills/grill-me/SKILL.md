---
name: grill-me
description: >-
  Interview the human relentlessly down every branch of the design tree before
  writing specs, ADRs, or requirements. Use at the start of a new baseline.
---

# Skill: Grilling Before Specification

## Mandatory Topics (cover all 9)
1. Purpose, users, and explicit non-goals
2. Domain terms and exact definitions (for `specs/glossary.yaml`)
3. Data models, file formats, and external interfaces
4. Error handling, boundaries, and edge cases
5. Quality targets (performance, determinism, platforms, security) with measurable numbers
6. Architecture and technology choices (for `specs/adr/`)
7. Test strategy: what each level tests and where test seams sit
8. Delivery, installation, and operations
9. Open risks

## Procedure
1. Read `specs/hlr.yaml` and existing files in `specs/`.
2. Ask **one** focused question per unresolved branch, always with your own concrete recommendation.
3. Keep asking until every branch is settled.
4. **Do not clear context:** Turn the settled answers directly into `specs/glossary.yaml`, `specs/adr/`, and `specs/spec.md`.

## Exit Criteria
- All 9 topics are settled with zero open questions.
- Every structural or technology decision is captured as an ADR (`write-adr`).
