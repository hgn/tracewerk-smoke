---
name: write-component-tests
description: >-
  Author independent black-box component tests in tests/component/ solely from
  the frozen specs/ baseline without viewing product code.
---

# Skill: Write Independent Component Tests

## Input (strictly blind)
- Only `specs/` (`hlr.yaml`, `requirements.yaml`, `glossary.yaml`, `spec.md`, `adr/`).
- `product/` is physically absent from the container.

## Rules
1. Write interface and behavior tests in `tests/component/` strictly from the contracts in `specs/spec.md` and `specs/adr/`.
2. Tag every test with its verified `REQ-NNNN` IDs.
3. Cover per requirement: normal path, boundary values, invalid inputs or error codes, and deterministic output.
4. Make no assumptions about internal module names or private classes.

## Output
- Executable test files in `tests/component/` plus coverage map (`req_id -> test_ids`) in `AgentRunResult`.
