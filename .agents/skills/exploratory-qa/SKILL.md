---
name: exploratory-qa
description: >-
  Exercise a built release candidate strictly as an external end user without
  reading source code, reporting reproducible defects and usability gaps.
---

# Skill: Exploratory Release QA

## Input
- Built release artifact plus `specs/hlr.yaml` and `specs/spec.md` (`:ro`).
- Zero access to `product/`, `tests/component/`, or `holdout/`.

## Focus
- Realistic end-to-end user workflows from `specs/hlr.yaml`.
- Hostile inputs: empty files, non-ASCII UTF-8, deep or invalid paths, duplicate IDs, large inputs, malformed syntax.
- Error messages: can a user understand the cause and fix immediately?

## Output
- Reproducible `defect` or enhancement items with exact commands, inputs, actual output, and expected output.
- Do not speculate on source-code causes. Do not edit files.
