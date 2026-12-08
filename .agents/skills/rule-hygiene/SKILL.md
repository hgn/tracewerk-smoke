---
name: rule-hygiene
description: >-
  Prevent prompt and governance rot by pruning, merging, or converting prose
  rules into executable validators whenever a rule is added or revised.
---

# Skill: Regel-Hygiene (Anti-Rot)

## Wann anwenden
- Nach jeder Escape-Analyse oder periodischen Durchsicht, bevor eine neue Regel in `.agents/` oder `AGENTS.md` aufgenommen wird.

## Prüfschritte (in dieser Reihenfolge)
1. **Automatisierbar?** Lässt sich die Regel als deterministischer Check in `factory/src/factory/validate.py` oder CI kodieren? → **Immer Code statt Prosa wählen!**
2. **Duplikat oder Widerspruch?** Prüfe `AGENTS.md`, `.agents/rules/`, `.agents/roles/` und `.agents/skills/` auf Überlappung oder Konflikt → **alte Regel streichen oder umschreiben, nie blind anhängen.**
3. **Budget-Check:** Prüfe alle harten Zeilenlimits (`AGENTS.md` ≤ 80, `rules` ≤ 50, `roles` ≤ 40, `skills` ≤ 150).
4. **Verifizieren:** `uv run --directory factory factory validate` muss grün bleiben.
