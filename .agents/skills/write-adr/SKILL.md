---
name: write-adr
description: >-
  Create an immutable Architecture Decision Record in specs/adr/ from a settled
  design decision. Use whenever structure, stack, or interfaces are decided.
---

# Skill: Write an ADR

## Rules
- Filename: `specs/adr/NNNN-short-slug.md` (four-digit sequential number, hyphens only).
- Never edit an accepted ADR (`status: accepted`). Create a new ADR with `supersedes: ADR-NNNN`.
- Max 60 lines. Keep prose tight and direct.

## Required Template
```markdown
---
id: ADR-NNNN
status: proposed # proposed | accepted | superseded
date: YYYY-MM-DD
supersedes: null
---

# ADR-NNNN: <Title>

## Context
<2 to 4 short sentences explaining the problem and constraints.>

## Decision
<Clear, testable imperative decision.>

## Rejected Alternatives
- <Alternative A>: <concrete reason for rejection>

## Consequences
- <Impact on implementation, tests, or operations>
```

## Verification
- Run `uv run --directory factory factory validate`.
