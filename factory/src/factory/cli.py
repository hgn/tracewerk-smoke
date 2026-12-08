from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Annotated

import typer

from factory.adapters import InvocationSpec, get_adapter
from factory.config import find_repo_root, load_role_cards, load_roles_config
from factory.gates import run_entry_gate, run_exit_gate, run_ticket_gate
from factory.github import export_feature_snapshot, init_github_labels
from factory.podman import (
    apply_verified_changes,
    build_podman_command,
    podman_available,
    stage_workspace,
)
from factory.ratchet import evaluate_ratchet, update_ratchet
from factory.selftest import run_selftest
from factory.validate import validate_git_diff, validate_repo

app = typer.Typer(
    name="factory",
    help="Deterministic engine, validators, gates, and Podman runner for Tracewerk.",
    no_args_is_help=True,
)
gate_app = typer.Typer(help="Deterministic gates (entry, ticket, exit).")
ratchet_app = typer.Typer(help="Metric ratchet baseline (check, update).")
app.add_typer(gate_app, name="gate")
app.add_typer(ratchet_app, name="ratchet")


def _root(repo_root: Path | None) -> Path:
    return repo_root.resolve() if repo_root is not None else find_repo_root()


@app.command()
def doctor(
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    root = _root(repo_root)
    checks: list[tuple[str, bool, str]] = [
        ("git", shutil.which("git") is not None, "required"),
        ("gh", shutil.which("gh") is not None, "required for GitHub control plane"),
        ("uv", shutil.which("uv") is not None, "required for Python engine"),
        ("agy", shutil.which("agy") is not None, "primary Gemini agent CLI"),
        ("codex", shutil.which("codex") is not None, "independent OpenAI verifier CLI"),
        ("podman", podman_available(), "required for Rootless container isolation"),
    ]
    branch_proc = subprocess.run(
        ["git", "-C", str(root), "show-ref", "--verify", "--quiet", "refs/heads/holdout/main"],
        check=False,
    )
    checks.append(("branch holdout/main", branch_proc.returncode == 0, "orphan holdout branch"))

    failed = False
    for name, ok, hint in checks:
        mark = "OK  " if ok else "MISS"
        typer.echo(f"[{mark}] {name:<20} {hint}")
        if not ok:
            failed = True
    if failed:
        raise typer.Exit(code=1)


@app.command()
def validate(
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    root = _root(repo_root)
    report = validate_repo(root)
    if report.ok:
        typer.echo(f"OK: {report.checked_files} files checked, 0 violations.")
        return
    for err in report.errors:
        typer.echo(f"ERROR: {err}", err=True)
    raise typer.Exit(code=1)


@app.command("validate-diff")
def validate_diff(
    role: Annotated[str, typer.Option("--role")],
    base: Annotated[str, typer.Option("--base")],
    head: Annotated[str, typer.Option("--head")],
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    root = _root(repo_root)
    violations = validate_git_diff(root, role, base, head)
    if not violations:
        typer.echo(f"OK: diff for role '{role}' matches path guard.")
        return
    for item in violations:
        typer.echo(f"ERROR: {item}", err=True)
    raise typer.Exit(code=1)


@ratchet_app.command("check")
def ratchet_check(
    metrics_json: Annotated[str | None, typer.Option("--metrics-json")] = None,
    allow_override: Annotated[bool, typer.Option("--allow-override")] = False,
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    root = _root(repo_root)
    report = validate_repo(root)
    observed: dict[str, float] = {"factory_validate_errors": float(len(report.errors))}
    if metrics_json:
        observed.update({k: float(v) for k, v in json.loads(metrics_json).items()})
    res = evaluate_ratchet(root, observed, allow_override=allow_override)
    for imp in res.improvements:
        typer.echo(f"IMPROVED: {imp}")
    for reg in res.regressions:
        typer.echo(f"REGRESSION: {reg}", err=True)
    if not res.ok:
        raise typer.Exit(code=1)
    typer.echo("OK: ratchet passed.")


@ratchet_app.command("update")
def ratchet_update(
    metrics_json: Annotated[str, typer.Option("--metrics-json")],
    allow_override: Annotated[bool, typer.Option("--allow-override")] = False,
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    root = _root(repo_root)
    observed = {k: float(v) for k, v in json.loads(metrics_json).items()}
    res = update_ratchet(root, observed, allow_override=allow_override)
    if not res.ok:
        for reg in res.regressions:
            typer.echo(f"REGRESSION: {reg}", err=True)
        raise typer.Exit(code=1)
    typer.echo("OK: ratchet updated.")


@gate_app.command("entry")
def gate_entry(
    baseline: Annotated[str, typer.Option("--baseline")],
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    res = run_entry_gate(_root(repo_root), baseline)
    for msg in res.messages:
        typer.echo(msg, err=not res.ok)
    if not res.ok:
        raise typer.Exit(code=1)


@gate_app.command("ticket")
def gate_ticket(
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    res = run_ticket_gate(_root(repo_root))
    for msg in res.messages:
        typer.echo(msg, err=not res.ok)
    if not res.ok:
        raise typer.Exit(code=1)


@gate_app.command("exit")
def gate_exit(
    milestone: Annotated[str, typer.Option("--milestone")],
    out_dir: Annotated[Path, typer.Option("--out-dir")],
    holdout_root: Annotated[Path | None, typer.Option("--holdout-root")] = None,
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    res = run_exit_gate(
        _root(repo_root),
        holdout_root=holdout_root,
        milestone=milestone,
        out_dir=out_dir,
    )
    for msg in res.messages:
        typer.echo(msg, err=not res.ok)
    if not res.ok:
        raise typer.Exit(code=1)


@app.command("init-github")
def init_github(
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    errors = init_github_labels(_root(repo_root))
    if errors:
        for err in errors:
            typer.echo(f"ERROR: {err}", err=True)
        raise typer.Exit(code=1)
    typer.echo("OK: all GitHub labels configured.")


@app.command("sync-snapshot")
def sync_snapshot(
    milestone: Annotated[str, typer.Option("--milestone")],
    out_file: Annotated[Path, typer.Option("--out-file")],
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    count = export_feature_snapshot(_root(repo_root), milestone, out_file)
    typer.echo(f"OK: exported {count} issues to {out_file}.")


@app.command()
def run(
    role: Annotated[str, typer.Argument(help="Role name from .agents/roles/")],
    prompt: Annotated[str, typer.Option("--prompt", help="Task prompt text")],
    skill: Annotated[str | None, typer.Option("--skill", help="Optional active skill name")] = None,
    issue: Annotated[str | None, typer.Option("--issue")] = None,
    holdout_root: Annotated[Path | None, typer.Option("--holdout-root")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    root = _root(repo_root)
    cards = load_role_cards(root)
    roles_cfg = load_roles_config(root)
    if role not in cards or role not in roles_cfg.roles:
        typer.echo(f"ERROR: unknown role '{role}'.", err=True)
        raise typer.Exit(code=1)

    card = cards[role]
    if skill is not None and skill not in card.skills:
        typer.echo(f"ERROR: skill '{skill}' is not assigned to role '{role}'.", err=True)
        raise typer.Exit(code=1)

    schema_path: Path | None = None
    target_skills = [skill] if skill else list(card.skills)
    schema_candidates = [
        Path(f"/workspace/.agents/skills/{name}/schema.json")
        for name in target_skills
        if (root / f".agents/skills/{name}/schema.json").is_file()
    ]
    if len(schema_candidates) == 1:
        schema_path = schema_candidates[0]

    model_cfg = roles_cfg.roles[role]
    adapter = get_adapter(model_cfg.adapter)
    skill_hint = f"Active role '{role}', assigned skills: {', '.join(target_skills)}."
    issue_hint = f" Issue #{issue}." if issue else ""
    full_prompt = f"{skill_hint}{issue_hint}\n\n{prompt}"
    inner_cmd = adapter.build_command(
        InvocationSpec(
            role=role,
            model_cfg=model_cfg,
            prompt=full_prompt,
            schema_path=schema_path,
        )
    )

    staged = stage_workspace(root, card, holdout_root=holdout_root)
    try:
        pod_cmd = build_podman_command(root, card, staged, inner_cmd)
        if dry_run:
            typer.echo("DRY-RUN: " + " ".join(pod_cmd))
            return
        if not podman_available():
            typer.echo("ERROR: podman is not installed locally.", err=True)
            raise typer.Exit(code=1)
        proc = subprocess.run(pod_cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            typer.echo(proc.stderr or proc.stdout, err=True)
            raise typer.Exit(code=proc.returncode)
        result = adapter.parse_output(role, proc.stdout)
        changed = apply_verified_changes(root, card, staged, holdout_root=holdout_root)
        typer.echo(
            json.dumps(
                {"result": result.model_dump(mode="json"), "applied_files": changed},
                indent=2,
            )
        )
    finally:
        shutil.rmtree(staged.root, ignore_errors=True)


@app.command()
def selftest(
    allow_no_podman: Annotated[bool, typer.Option("--allow-no-podman")] = False,
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    checks = run_selftest(_root(repo_root), allow_no_podman=allow_no_podman)
    failed = False
    for check in checks:
        typer.echo(f"[{check.status:<4}] {check.name}: {check.detail}")
        if check.status == "FAIL":
            failed = True
    if failed:
        raise typer.Exit(code=1)
