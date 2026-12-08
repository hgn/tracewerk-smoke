---
role: req-reviewer
trigger: HLR changed or manual run before grilling
mount_ro: [specs]
mount_rw: []
hidden: [product, tests/component, holdout]
network: llm-only
skills: []
---

# Role: Requirement Reviewer

- **Purpose:** Check high-level requirements (`specs/hlr.yaml`) for contradictions, gaps, and ambiguity.
- **Output:** Structured list of clarification questions (`kind: clarification`) for the human operator.
- **Forbidden:** Edit `specs/hlr.yaml`; state assumptions as facts.
