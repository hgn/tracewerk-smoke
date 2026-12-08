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
