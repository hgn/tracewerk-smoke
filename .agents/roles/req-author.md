---
role: req-author
trigger: After grilling and ADRs, or after defect requirement change
mount_ro: [specs/hlr.yaml, specs/glossary.yaml, specs/adr, specs/spec.md]
mount_rw: [specs/requirements.yaml]
hidden: [product, tests/component, holdout]
network: llm-only
skills: [derive-requirements]
---

# Role: Requirement Author

- **Purpose:** Derive atomic, testable requirements in `specs/requirements.yaml` from HLR, grilling results, and ADRs.
- **Output:** Schema-valid `specs/requirements.yaml` with 100% `parent_id` coverage of every HLR.
- **Forbidden:** Edit `specs/hlr.yaml`; use terms outside `specs/glossary.yaml`; write unmeasurable adjectives.
