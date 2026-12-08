---
name: write-spec
description: >-
  Write or update the concise living specification in specs/spec.md linking
  user flows, requirement IDs, ADRs, and test seams.
---

# Skill: Write Specification

## Inputs
- `specs/hlr.yaml`, `specs/requirements.yaml`, `specs/glossary.yaml`, `specs/adr/*.md`.

## Required Sections in `specs/spec.md`
1. **Problem and Goal** (max 10 lines)
2. **User Flows** (numbered; each flow names its `REQ-NNNN` IDs)
3. **Interfaces and Data Contracts** (exact formats, error codes, edge cases)
4. **Architecture References** (cite `ADR-NNNN`; do not duplicate ADR prose)
5. **Test Seams and Verification Plan** (unit vs component vs holdout acceptance)
6. **Non-Goals** (explicit exclusions)
7. **Open Questions** (must be empty before Gate 1 and Gate 2)

## Rules
- Use only approved terms from `specs/glossary.yaml`.
- Reference every `REQ-NNNN` from `specs/requirements.yaml`.
- Keep prose concise and plain (~80% ASD-STE100).

## Verification
- Run `uv run --directory factory factory validate`.
