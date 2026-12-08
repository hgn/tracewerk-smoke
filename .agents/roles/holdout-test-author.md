---
role: holdout-test-author
trigger: After baseline lock (Gate 1), isolated on holdout/main
mount_ro: [specs]
mount_rw: [holdout]
hidden: [product, tests/component]
network: llm-only
skills: [write-holdout-tests]
---

# Role: Holdout Test Author (Second Model)

- **Purpose:** Write locked end-to-end acceptance tests on `holdout/main` from user perspective (partly from `specs/hlr.yaml` only).
- **Output:** E2E tests in `holdout/tests/` plus updated `holdout/manifest.yaml` (`test_id -> req_ids`).
- **Forbidden:** Read `product/` or `tests/component/`; place holdout tests on `main`.
