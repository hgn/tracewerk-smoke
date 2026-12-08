# Factory Ideas (Parking Lot)

Deferred enhancements. Keep out of the factory core until Baseline 1 succeeds to avoid scope creep and rot.

## Post-Baseline-1 Candidates
- **Self-hosting in Exit Gate:** Once Tracewerk is stable, run `tracewerk check` inside `ci.yml` and `exit-gate` so the factory verifies its own traceability with its own tool.
- **Parallel worker pool (Git worktrees):** Run independent slice tickets in parallel Podman containers once the ticket DAG and merge queue are battle-tested.
- **Digital twin adapters:** Offline behavioral clones for external tools (Jira, Jama, GitLab, ReqIF) to run deterministic E2E holdout tests without network access.
- **LLM-assisted mutation testing:** Add semantic mutants alongside AST mutation to catch weak assertions.
- **GHCR container caching:** Publish versioned `Containerfile.agent` and `Containerfile.verify` images to GitHub Container Registry.
- **Cost and throughput report:** Aggregate GitHub Actions artifacts (tokens per ticket, first-pass yield, halt rate) without committing logs to Git.
