---
name: write-holdout-tests
description: >-
  Author isolated end-to-end acceptance (holdout) tests on the holdout/main
  orphan branch solely from specs/ without viewing product or component tests.
---

# Skill: Write Locked Holdout Acceptance Tests

## Input (strictly isolated)
- Only `specs/` (`:ro`) and `holdout/` (`:rw` on orphan branch `holdout/main`).
- Neither `product/` nor `tests/component/` is visible.

## Rules
1. Exercise only the public user interface (CLI, API, or files) from an end-user view.
2. Derive at least 30% of scenarios directly from `specs/hlr.yaml` alone, independent of `requirements.yaml` wording.
3. Keep `holdout/manifest.yaml` exact with `test_id`, `req_ids`, `hlr_only: true|false`, and `description`.
4. Emit clear, single-line observed-behavior failure messages. Exit Gate returns only that line, never holdout source code.
