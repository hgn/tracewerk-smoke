---
name: escape-analysis
description: >-
  Perform root-cause escape analysis for every post-integration defect, group it
  into an error class, and prescribe a double fix in both product and factory.
---

# Skill: Escape Analysis and Double Fix

Every escaped defect is fixed twice: once in the product, once in the factory.

## Procedure
1. Read the triage verdict and reproduction evidence.
2. Assign exactly one primary escape cause:
   - `requirement`: missing, ambiguous, or conflicting spec
   - `test`: gap in unit, component, or holdout suite
   - `harness`: validator, ratchet, linter, path guard, or skill contract missed it
   - `implementation`: both implementer and second-model reviewer missed it
3. Update `factory/registry/error-classes.yaml`:
   - Matching class (`EC-NNNN`): increment `occurrences` and tighten its guard.
   - New class: add one minimal `EC-NNNN` record.
4. Specify both fixes:
   - **Product fix:** bugfix ticket with regression test (`REQ-ID`) or baseline change proposal.
   - **Factory fix:** executable validator, new test pattern, or pruned rule via `rule-hygiene`.
5. Append one brief entry to `factory/registry/experiments.yaml` and run `factory validate`.
   *Done when:* both registries validate cleanly and both product and factory actions are concrete.

## Red Flags
- Closing a defect with only a product fix and no factory improvement.
- Appending a new prose rule when a deterministic check in `validate.py` could catch the class.
