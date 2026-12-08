---
name: escape-analysis
description: >-
  Perform root-cause escape analysis for every defect found after integration or
  release, classify error classes, and propose both product and factory fixes.
---

# Skill: Escape Analysis and Error Classes

## Core Rule
Fix every escaped defect **twice**: in the product and in the factory.

## Procedure
1. Inspect the confirmed defect and assign one primary escape cause:
   - `requirement`: missing, ambiguous, or conflicting requirement
   - `test`: gap in unit, component, or holdout tests
   - `harness`: validator, ratchet, linter, path guard, or skill contract failed to catch it
   - `implementation`: both implementer and reviewer missed it
2. Update `factory/registry/error-classes.yaml`:
   - Match an existing class (`EC-NNNN`): increment `occurrences` and check if the guard needs tightening.
   - New class: add one minimal `EC-NNNN` entry.
3. Define both actions:
   - **Product fix:** bugfix ticket with regression test (`REQ-ID`) or requirement change.
   - **Factory fix:** new test pattern, deterministic validator in `factory/`, or pruned rule (run `rule-hygiene`).
4. Record the lesson briefly in `factory/registry/experiments.yaml`.
