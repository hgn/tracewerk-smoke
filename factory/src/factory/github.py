from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

FACTORY_LABELS: tuple[tuple[str, str, str], ...] = (
    ("status:open", "0e8a16", "Ticket ready for implementation"),
    ("status:in-progress", "fbca04", "Ticket currently in progress"),
    ("status:in-review", "1d76db", "PR in independent second-model review"),
    ("status:done", "5319e7", "Ticket verified and merged"),
    ("status:blocked", "d93f0b", "Ticket blocked by clarification or dependency"),
    ("type:slice", "0052cc", "Vertical feature slice"),
    ("type:defect", "b60205", "Defect found after integration or release"),
    ("type:clarification", "e99695", "Contradiction or question for human operator"),
    ("type:audit", "bfdadc", "Finding from periodic multi-role audit"),
    ("gate:halt", "b60205", "Loop halted; human decision required"),
    ("gate:human-decision", "d4c5f9", "Waiting on a human gate decision"),
    ("run:agent", "c2e0c6", "Trigger isolated agent container run"),
    ("role:implementer", "c5def5", "PR opened by implementer role"),
    ("severity:escape", "d93f0b", "Escaped defect; escape analysis required"),
    ("ratchet:human-override", "f9d0c4", "Approved human ratchet baseline override"),
)


@dataclass(frozen=True)
class GhResult:
    ok: bool
    stdout: str
    stderr: str


def _run_gh(args: list[str], cwd: Path) -> GhResult:
    proc = subprocess.run(
        ["gh", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )
    return GhResult(ok=proc.returncode == 0, stdout=proc.stdout, stderr=proc.stderr)


def init_github_labels(repo_root: Path) -> list[str]:
    errors: list[str] = []
    for name, color, desc in FACTORY_LABELS:
        res = _run_gh(
            ["label", "create", name, "--color", color, "--description", desc, "--force"],
            cwd=repo_root,
        )
        if not res.ok:
            errors.append(f"Label '{name}': {res.stderr.strip()}")
    return errors


def export_feature_snapshot(repo_root: Path, milestone: str, out_file: Path) -> int:
    res = _run_gh(
        [
            "issue",
            "list",
            "--state",
            "all",
            "--milestone",
            milestone,
            "--limit",
            "500",
            "--json",
            "number,title,state,labels,url,updatedAt",
        ],
        cwd=repo_root,
    )
    if not res.ok:
        msg = f"gh issue list failed: {res.stderr.strip()}"
        raise RuntimeError(msg)

    raw_items: list[dict[str, Any]] = json.loads(res.stdout or "[]")
    snapshot = [
        {
            "id": f"GH-{item['number']}",
            "title": item["title"],
            "state": item["state"],
            "labels": [lbl["name"] for lbl in item.get("labels", [])],
            "passes": item["state"] == "CLOSED",
            "url": item["url"],
        }
        for item in raw_items
    ]
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    return len(snapshot)


def validate_slices_dag(slices: list[dict[str, Any]]) -> list[str]:
    """Return error list if slices contain unknown dependencies or cycles."""
    slugs = {str(s["slug"]) for s in slices}
    errors: list[str] = []
    graph: dict[str, list[str]] = {}
    for item in slices:
        slug = str(item["slug"])
        deps = [str(d) for d in item.get("depends_on", [])]
        for dep in deps:
            if dep not in slugs:
                errors.append(f"Slice '{slug}' depends on unknown slice '{dep}'.")
        graph[slug] = [d for d in deps if d in slugs]

    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dep in graph.get(node, []):
            if dfs(dep):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    for slug in sorted(graph):
        if dfs(slug):
            errors.append(f"Cycle detected in slice dependencies involving '{slug}'.")
            break
    return errors


def format_slice_issue_body(slice_item: dict[str, Any]) -> str:
    req_ids = ", ".join(str(r) for r in slice_item.get("req_ids", []))
    deps = ", ".join(str(d) for d in slice_item.get("depends_on", [])) or "none"
    paths = ", ".join(str(p) for p in slice_item.get("allowed_paths", []))
    criteria = "\n".join(f"- [ ] {c}" for c in slice_item.get("acceptance_criteria", []))
    seam = str(slice_item.get("test_seam", ""))
    return (
        f"### Requirement IDs\n{req_ids}\n\n"
        f"### Dependencies\n{deps}\n\n"
        f"### Allowed Write Paths\n{paths}\n\n"
        f"### Acceptance Criteria\n{criteria}\n\n"
        f"### Test Seam\n{seam}\n"
    )


def create_slice_issues(
    repo_root: Path,
    slices_file: Path,
    milestone: str,
    *,
    dry_run: bool = False,
) -> list[str]:
    raw = json.loads(slices_file.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and isinstance(raw.get("result"), dict):
        raw = raw["result"]
    slices_raw = raw.get("slices", raw) if isinstance(raw, dict) else raw
    if not isinstance(slices_raw, list) or not slices_raw:
        msg = f"{slices_file}: expected a non-empty 'slices' list."
        raise ValueError(msg)

    dag_errors = validate_slices_dag(slices_raw)
    if dag_errors:
        raise ValueError("\n".join(dag_errors))

    created: list[str] = []
    for item in slices_raw:
        title = f"[SLICE] {item['title']}"
        body = format_slice_issue_body(item)
        if dry_run:
            created.append(f"DRY-RUN: would create '{title}' ({item['slug']}) in {milestone}")
            continue
        res = _run_gh(
            [
                "issue",
                "create",
                "--title",
                title,
                "--label",
                "type:slice,status:open",
                "--milestone",
                milestone,
                "--body",
                body,
            ],
            cwd=repo_root,
        )
        if not res.ok:
            msg = f"Failed to create issue '{title}': {res.stderr.strip()}"
            raise RuntimeError(msg)
        created.append(res.stdout.strip())
    return created


@dataclass(frozen=True)
class TicketIssue:
    number: str
    title: str
    body: str
    labels: tuple[str, ...]


@dataclass(frozen=True)
class JournalStep:
    role: str
    adapter: str
    model: str
    status: str
    elapsed_seconds: float
    detail: str
    usage: str = "-"


def fetch_issue(repo_root: Path, issue_number: str) -> TicketIssue:
    res = _run_gh(
        ["issue", "view", str(issue_number), "--json", "number,title,body,labels"],
        cwd=repo_root,
    )
    if not res.ok:
        msg = f"gh issue view #{issue_number} failed: {res.stderr.strip()}"
        raise RuntimeError(msg)
    data: dict[str, Any] = json.loads(res.stdout)
    labels = tuple(str(item["name"]) for item in data.get("labels", []))
    return TicketIssue(
        number=str(data["number"]),
        title=str(data["title"]),
        body=str(data.get("body", "")),
        labels=labels,
    )


def set_issue_status(repo_root: Path, issue_number: str, target_status: str) -> None:
    status_labels = (
        "status:open",
        "status:in-progress",
        "status:in-review",
        "status:done",
        "status:blocked",
    )
    to_remove = [lbl for lbl in status_labels if lbl != target_status]
    args = ["issue", "edit", str(issue_number), "--add-label", target_status]
    for lbl in to_remove:
        args.extend(["--remove-label", lbl])
    _run_gh(args, cwd=repo_root)


def mark_issue_halt(
    repo_root: Path,
    issue_number: str,
    sender: str,
    reason: str,
    *,
    journal_md: str | None = None,
) -> None:
    _run_gh(
        [
            "issue",
            "edit",
            str(issue_number),
            "--add-label",
            "gate:halt,status:blocked",
            "--remove-label",
            "status:in-progress,status:in-review",
        ],
        cwd=repo_root,
    )
    comment = (
        f"{sender} to Human Operator: Halt #{issue_number}\n\n"
        f"- **Status:** `halt`\n"
        f"- **Reason:** {reason}\n"
        f"- **Action:** Resolve in issue, remove `gate:halt`, restore `status:open`, and re-run.\n"
    )
    if journal_md:
        comment += f"\n{journal_md}"
    _run_gh(["issue", "comment", str(issue_number), "--body", comment], cwd=repo_root)


def format_execution_journal(
    issue_number: str,
    branch: str,
    attempts: int,
    changed_files: list[str],
    steps: list[JournalStep],
    *,
    reviewer_verdict: str | None = None,
    auto_merge_status: str | None = None,
) -> str:
    rows = "\n".join(
        f"| `{s.role}` | `{s.adapter}` / `{s.model}` | `{s.status}` "
        f"| {s.elapsed_seconds:.1f}s | {s.usage} | {s.detail} |"
        for s in steps
    )
    files_list = ", ".join(f"`{f}`" for f in changed_files) or "none"
    extra_lines: list[str] = []
    if reviewer_verdict is not None:
        extra_lines.append(f"- **Reviewer verdict:** `{reviewer_verdict}`")
    if auto_merge_status is not None:
        extra_lines.append(f"- **GitHub auto-merge:** `{auto_merge_status}`")
    extra_block = ("\n" + "\n".join(extra_lines)) if extra_lines else ""
    return (
        f"Coordinator to Human Operator: Handoff #{issue_number}\n\n"
        f"### Execution Journal\n"
        f"- **Branch:** `{branch}`\n"
        f"- **Attempts:** {attempts}\n"
        f"- **Changed files:** {files_list}{extra_block}\n\n"
        f"| Role | Model | Status | Elapsed | Usage | Summary |\n"
        f"| --- | --- | --- | --- | --- | --- |\n"
        f"{rows}\n"
    )


def commit_and_open_ticket_pr(
    repo_root: Path,
    *,
    issue_number: str,
    issue_title: str,
    changed_files: list[str],
    journal_md: str,
) -> str:
    """Create or update ticket/gh-<nr> branch, commit with -s, push, and open/update PR."""
    branch = f"ticket/gh-{issue_number}"
    subprocess.run(
        ["git", "-C", str(repo_root), "checkout", "-B", branch],
        check=True,
        capture_output=True,
        text=True,
    )
    for rel in changed_files:
        subprocess.run(
            ["git", "-C", str(repo_root), "add", "--", rel],
            check=True,
            capture_output=True,
            text=True,
        )
    status = subprocess.run(
        ["git", "-C", str(repo_root), "status", "--porcelain"],
        check=True,
        capture_output=True,
        text=True,
    )
    if status.stdout.strip():
        clean_title = issue_title.removeprefix("[SLICE]").strip()
        subject = f"product: {clean_title.lower()}"[:72].rstrip(".")
        subprocess.run(
            [
                "git",
                "-C",
                str(repo_root),
                "commit",
                "-s",
                "-m",
                subject,
                "-m",
                f"Closes #{issue_number}",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    subprocess.run(
        ["git", "-C", str(repo_root), "push", "-u", "origin", branch],
        check=True,
        capture_output=True,
        text=True,
    )

    existing = _run_gh(
        ["pr", "list", "--head", branch, "--state", "open", "--json", "url"],
        cwd=repo_root,
    )
    if existing.ok and existing.stdout.strip():
        prs: list[dict[str, Any]] = json.loads(existing.stdout)
        if prs:
            pr_url = str(prs[0]["url"])
            _run_gh(["pr", "comment", pr_url, "--body", journal_md], cwd=repo_root)
            return pr_url

    pr_body = f"Closes #{issue_number}\n\n{journal_md}"
    created = _run_gh(
        [
            "pr",
            "create",
            "--head",
            branch,
            "--base",
            "main",
            "--title",
            issue_title,
            "--label",
            "role:implementer",
            "--body",
            pr_body,
        ],
        cwd=repo_root,
    )
    if not created.ok:
        msg = f"gh pr create failed: {created.stderr.strip()}"
        raise RuntimeError(msg)
    return created.stdout.strip()


def post_pr_comment(repo_root: Path, pr_url: str, body: str) -> GhResult:
    return _run_gh(["pr", "comment", pr_url, "--body", body], cwd=repo_root)


def enable_pr_auto_merge(repo_root: Path, pr_url: str) -> tuple[bool, str]:
    res = _run_gh(
        ["pr", "merge", pr_url, "--auto", "--squash", "--delete-branch"],
        cwd=repo_root,
    )
    if res.ok:
        return True, "enabled"
    detail = (res.stderr or res.stdout).strip() or "gh pr merge --auto exited non-zero"
    return False, detail.splitlines()[0][:160]
