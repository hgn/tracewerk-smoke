---
id: ADR-0001
status: accepted
date: 2026-12-09
supersedes: null
---

# ADR-0001: Standard-Library Python 3.12+ Module CLI

## Context
Baseline 1 needs a minimal Linux CLI with zero third-party runtime packages.

## Decision
Implement `product/src/slugify/` using Python 3.12+ standard library only
(`argparse` with `add_help=False, allow_abbrev=False`, `re`, `sys`), run via
`PYTHONPATH=product/src python3 -m slugify`. Run tests with `pytest`.

## Consequences
- Zero external runtime dependencies in Rootless Podman.
- All CLI contracts are verifiable via subprocess stdout, stderr, and exit code.
