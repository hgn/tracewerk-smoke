---
name: rule-hygiene
description: >-
  Prevent prompt and governance rot by pruning, merging, or converting prose
  rules into executable validators whenever a rule is added or revised.
---

# Skill: Rule Hygiene (Anti-Rot)

## When to Run
- After every escape analysis or role audit, before adding or editing any rule in `.agents/` or `AGENTS.md`.

## Steps (in order)
1. **Can code enforce it?** If the rule is deterministic, add a check to `factory/src/factory/validate.py` or CI instead of prose.
2. **Duplicate or conflict?** Search `AGENTS.md`, `.agents/rules/`, `.agents/roles/`, and `.agents/skills/`. Delete or rewrite stale rules instead of appending.
3. **Budget check:** Verify all line limits (`AGENTS.md` <= 80, rules <= 50, roles <= 40, skills <= 150) and plain English STE style.
4. **Verify:** Run `uv run --directory factory factory validate`.
