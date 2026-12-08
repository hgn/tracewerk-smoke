---
description: Code style, documentation, naming, tooling, and git rules.
---

# Style, Naming, and Tooling Rules

## Language and Prose
- Write all repository files in plain English (about 80% ASD-STE100 Simplified Technical English): short sentences, active voice, one term per concept.
- Chat replies follow the user language. Repository content is always English.
- Do not use em-dashes or en-dashes as punctuation. Use commas, colons, parentheses, or separate sentences.
- Cut filler words and AI phrasing. Keep every document below its CI line cap.

## Filenames and Formatting
- Use hyphens (`-`) in all filenames. Never use underscores (`_`), except Python dunder files (`__init__.py`) and GitHub standard names (`ISSUE_TEMPLATE`, `PULL_REQUEST_TEMPLATE.md`).
- Importable Python modules use one lowercase word (`gates.py`, `podman.py`).
- Use UTF-8, LF line endings, final newline, no trailing whitespace, max 100 columns.

## Code and Minimal Comments
- Prefer the standard library. Add a third-party dependency only when it clearly earns its place.
- Prefer self-documenting names over comments. Comment only why, never what. No banner comments.
- Add docstrings only where a function contract is not obvious from its signature.
- Shell scripts only for trivial glue (< 10 lines). Use Python for anything larger.
- CLI tools write results to stdout and diagnostics to stderr. No logging framework. No emoji. Respect `NO_COLOR` and `isatty()`. Use `LC_ALL=C` and `time.monotonic()`.

## Standard Tooling
- Engine and CLI: Python 3.12+, `uv`, `ruff` (format + lint), `pytest`.
- Isolation and control plane: Rootless `podman`, `gh`, GitHub Actions, `agy` (primary agent CLI).

## Git Commits
- Linux kernel commit style: `subsystem: imperative summary` (<= 75 chars, no trailing period).
- Wrap commit body at 72 columns, explain why, and include `Signed-off-by:` (`git commit -s`).
- Off-hours rule: never stamp weekday commits between 07:00 and 21:00 local time.
