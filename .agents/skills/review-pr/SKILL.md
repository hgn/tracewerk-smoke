---
name: review-pr
description: >-
  Independently review a pull request diff against the Definition of Done,
  requirement coverage, ADRs, glossary, and test quality using a second model.
---

# Skill: Independent PR Review (Second Model)

## Definition of Done Checklist (check all 7)
1. **Scope:** Changes stay strictly within ticket `allowed_paths` inside `product/`.
2. **Test quality:** Tests cover all acceptance criteria and error paths, avoid tautologies, and include explicit `REQ-*` tags.
3. **Requirements:** Every linked `REQ-*` is fully and accurately satisfied.
4. **ADRs:** No accepted ADR in `specs/adr/` is violated.
5. **Glossary and style:** Identifiers, messages, and docs follow `specs/glossary.yaml` and `.agents/rules/03-style-and-conventions.md`.
6. **Code quality:** Clear boundaries, minimal comments (why only), no dead code, no shortcuts.
7. **Checks:** Unit tests, component tests, and lint pass.

## Output (`AgentRunResult`)
- Return `status: "ok"` only when all 7 items pass.
- Otherwise return `status: "changes_requested"` with exact findings (`file`, `line`, `rule_or_req`, `expected`, `actual`).
- Do not modify any file.
