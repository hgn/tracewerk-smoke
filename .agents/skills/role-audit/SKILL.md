---
name: role-audit
description: >-
  Conduct a periodic multi-perspective audit (user, architecture, test, ops,
  anti-rot) and emit prioritized decision issues without modifying code.
---

# Skill: Periodic Role Audit

## 5 Perspectives (brief and concrete)
1. **User:** usability, clear error messages, real gaps against `specs/hlr.yaml`.
2. **Architecture:** drift from `specs/adr/`, growing coupling, broken module boundaries.
3. **Test:** weak assertions, missing edge cases, mutation gaps, blind spots.
4. **Ops:** build and runtime speed, container hardening, dependencies, reproducibility.
5. **Anti-rot:** stale files, overgrown rules or skills, dead references, naming violations.

## Output
- At most 5 prioritized `audit-finding` items with concrete substance (no trivia).
- Each finding includes `perspective`, `severity`, `evidence` (file or metric), and `proposed_decision`.
- Do not modify any file.
