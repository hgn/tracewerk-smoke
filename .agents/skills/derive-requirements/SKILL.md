---
name: derive-requirements
description: >-
  Derive atomic, testable requirements in specs/requirements.yaml from HLR,
  grilling outcomes, glossary, and ADRs.
---

# Skill: Derive Requirements

## Inputs
- `specs/hlr.yaml`, `specs/glossary.yaml`, `specs/adr/*.md`, grilling outcomes.

## Rules per Requirement (`REQ-NNNN`)
1. **Atomic:** State exactly one requirement per ID.
2. **Traceable:** Name a valid `parent_id` from `specs/hlr.yaml`.
3. **Testable:** Include a concrete criterion. State a measurable number for performance or volume.
4. **Glossary-clean:** Use only terms from `specs/glossary.yaml`. Avoid all `forbidden_aliases`.
5. **Complete:** Every HLR has at least one derived requirement.
6. **Immutable HLR:** Never edit `specs/hlr.yaml`. On any HLR conflict, emit `HALT`.

## Format (`specs/requirements.yaml`)
```yaml
requirements:
  - id: REQ-0001
    parent_id: HLR-0001
    title: <short title>
    statement: <clear mandatory statement>
    verification: unit | component | acceptance
    criterion: <measurable pass criterion>
```

## Verification
- Run `uv run --directory factory factory validate`.
