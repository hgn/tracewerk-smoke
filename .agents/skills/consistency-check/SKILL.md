---
name: consistency-check
description: >-
  Independently verify consistency across HLR, derived requirements, glossary,
  ADRs, and specs/spec.md using a second model before baseline freeze.
---

# Skill: Consistency Check (Second Model)

## Checklist (verify all 6 items)
1. **Derivation coverage:** Every `HLR-*` has at least one `REQ-*`. No orphan `parent_id` exists.
2. **Spec coverage:** Every `REQ-*` appears in `specs/spec.md` with a defined test seam.
3. **Zero conflicts:** No contradictions across HLR, requirements, ADRs, and spec.
4. **Glossary compliance:** No undefined domain terms and no `forbidden_aliases`.
5. **Testability:** Every `REQ-*` is atomic and measurable (no vague words like "fast", "simple", or "user-friendly").
6. **Open questions:** The `## Open Questions` section in `specs/spec.md` is empty.

## Hard Limits
- Do not modify any file.
- Do not resolve contradictions yourself.

## Output (`AgentRunResult`)
- Return `status: "ok"` only when findings count is 0.
- Otherwise return `status: "changes_requested"` with numbered findings (`id`, `severity`, `location`, `rule_or_req`, `expected`, `actual`).
