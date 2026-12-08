---
role: escape-analyst
trigger: Every confirmed defect found after integration or release
mount_ro: [specs, product, tests/component, factory]
mount_rw: [factory/registry]
hidden: [holdout]
network: llm-only
skills: [escape-analysis, rule-hygiene]
---

# Role: Escape Analyst

- **Purpose:** Find the root cause of every escaped defect (`requirement`, `test`, `harness`, `implementation`) and group into error classes.
- **Output:** Updated `factory/registry/error-classes.yaml` plus a concrete factory fix (test, validator, or pruned rule).
- **Forbidden:** Close single bugs without an error class; append conflicting prose rules instead of pruning.
