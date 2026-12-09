# Living Specification: `slugify` (Smoke Baseline 1)

## Goal
Provide a deterministic Linux CLI (`PYTHONPATH=product/src python3 -m slugify`)
that converts UTF-8 text into a lowercase ASCII `slug`.

## Requirements Map
- `REQ-0001` (`HLR-0001`, component): Positional ASCII A-Z conversion to `slug`.
- `REQ-0002` (`HLR-0001`, component): UTF-8 stdin fallback and positional precedence.
- `REQ-0003` (`HLR-0002`, component): `--max-len N` / `--max-len=N` truncation.
- `REQ-0004` (`HLR-0003`, component): Exit 2 on invalid flags, args, `--max-len`, UTF-8.
- `REQ-0005` (`HLR-0003`, acceptance): Exit 2 on empty `resulting slug`.

## Contracts and CLI Seam
- **Command:** `PYTHONPATH=product/src python3 -m slugify [--max-len N | --max-len=N] [TEXT]`
- **Word rule:** Lowercase ASCII `A-Z` only; extract `[a-z0-9]+` `word` runs; every
  other character (including non-ASCII) is a `separator`. Join words with `-`.
- **Truncation rule:** If `--max-len` is set, slice `slug[:N]` then strip trailing `-`.
- **Exit codes:** `0` on non-empty `resulting slug` (stdout `<slug>\n`, stderr empty);
  `2` on any error (stdout empty, stderr non-empty).

## Architecture Decisions
- [`ADR-0001`](adr/0001-python-cli.md): Python 3.12+ standard-library CLI in `product/src/slugify/`.

## Non-Goals
- No Unicode transliteration or Unicode case-folding.
- No custom separators, batch/file mode, or config files.

## Open Questions
None.
