"""CLI der Tracewerk Software-Fabrik (`factory`)."""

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
    help="Deterministische Engine, Validatoren, Tore und Podman-Runner der Tracewerk-Fabrik.",
    no_args_is_help=True,
)
gate_app = typer.Typer(help="Deterministische Tore (entry, ticket, exit).")
ratchet_app = typer.Typer(help="Kennzahlen-Sperrklinke (check, update).")
app.add_typer(gate_app, name="gate")
app.add_typer(ratchet_app, name="ratchet")


def _root(repo_root: Path | None) -> Path:
    return repo_root.resolve() if repo_root is not None else find_repo_root()


@app.command()
def doctor(
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    """Prüft alle Host-Voraussetzungen (git, gh, uv, agy, podman, holdout/main)."""
    root = _root(repo_root)
    checks: list[tuple[str, bool, str]] = [
        ("git", shutil.which("git") is not None, "benötigt"),
        ("gh", shutil.which("gh") is not None, "benötigt für GitHub Control-Plane"),
        ("uv", shutil.which("uv") is not None, "benötigt für Python-Engine"),
        ("agy", shutil.which("agy") is not None, "Haupt-Agenten-Ökosystem"),
        ("podman", podman_available(), "benötigt für Rootless-Container-Isolation"),
    ]
    branch_proc = subprocess.run(
        ["git", "-C", str(root), "show-ref", "--verify", "--quiet", "refs/heads/holdout/main"],
        check=False,
    )
    checks.append(("branch holdout/main", branch_proc.returncode == 0, "Orphan-Holdout-Branch"))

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
    """Prüft alle Anti-Rot-, Schema-, Traceability-, Glossar- und Modell-Unabhängigkeits-Regeln."""
    root = _root(repo_root)
    report = validate_repo(root)
    if report.ok:
        typer.echo(f"OK: {report.checked_files} Dateien geprüft, 0 Verstöße.")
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
    """Prüft Git-Diff gegen die erlaubten Schreibpfade einer Rolle."""
    root = _root(repo_root)
    violations = validate_git_diff(root, role, base, head)
    if not violations:
        typer.echo(f"OK: Diff für Rolle '{role}' entspricht Pfadschutz.")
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
    """Prüft beobachtete Kennzahlen gegen die Sperrklinke (factory/config/ratchet.json)."""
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
    typer.echo("OK: Ratchet bestanden.")


@ratchet_app.command("update")
def ratchet_update(
    metrics_json: Annotated[str, typer.Option("--metrics-json")],
    allow_override: Annotated[bool, typer.Option("--allow-override")] = False,
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    """Hebt die Basislinie bei Verbesserungen an (senkt nur mit --allow-override)."""
    root = _root(repo_root)
    observed = {k: float(v) for k, v in json.loads(metrics_json).items()}
    res = update_ratchet(root, observed, allow_override=allow_override)
    if not res.ok:
        for reg in res.regressions:
            typer.echo(f"REGRESSION: {reg}", err=True)
        raise typer.Exit(code=1)
    typer.echo("OK: Ratchet aktualisiert.")


@gate_app.command("entry")
def gate_entry(
    baseline: Annotated[str, typer.Option("--baseline")],
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    """Tor 1: Friert specs/ nach erfolgreicher Validierung mit SHA256-Prüfsummen ein."""
    res = run_entry_gate(_root(repo_root), baseline)
    for msg in res.messages:
        typer.echo(msg, err=not res.ok)
    if not res.ok:
        raise typer.Exit(code=1)


@gate_app.command("ticket")
def gate_ticket(
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    """Tor 2: Prüft unveränderte Baseline und leere offene Fragen vor Ticket-Start."""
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
    """Tor 3: Prüft Validierung, Ratchet, Holdout-Tests und erzeugt das Nachweispaket."""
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
    """Legt alle Fabrik-Labels idempotent im verknüpften GitHub-Repo an."""
    errors = init_github_labels(_root(repo_root))
    if errors:
        for err in errors:
            typer.echo(f"ERROR: {err}", err=True)
        raise typer.Exit(code=1)
    typer.echo("OK: Alle GitHub-Labels eingerichtet.")


@app.command("sync-snapshot")
def sync_snapshot(
    milestone: Annotated[str, typer.Option("--milestone")],
    out_file: Annotated[Path, typer.Option("--out-file")],
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    """Exportiert GitHub-Issues eines Milestones als feature_list.json-Snapshot."""
    count = export_feature_snapshot(_root(repo_root), milestone, out_file)
    typer.echo(f"OK: {count} Issues nach {out_file} exportiert.")


@app.command()
def run(
    role: Annotated[str, typer.Argument(help="Rollenname aus .agents/roles/")],
    prompt: Annotated[str, typer.Option("--prompt", help="Auftrag / Prompt-Text")],
    issue: Annotated[str | None, typer.Option("--issue")] = None,
    holdout_root: Annotated[Path | None, typer.Option("--holdout-root")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    repo_root: Annotated[Path | None, typer.Option("--repo-root")] = None,
) -> None:
    """Führt genau eine Rolle isoliert im Rootless-Podman-Container aus."""
    root = _root(repo_root)
    cards = load_role_cards(root)
    roles_cfg = load_roles_config(root)
    if role not in cards or role not in roles_cfg.roles:
        typer.echo(f"ERROR: Unbekannte Rolle '{role}'.", err=True)
        raise typer.Exit(code=1)

    card = cards[role]
    model_cfg = roles_cfg.roles[role]
    adapter = get_adapter(model_cfg.adapter)
    full_prompt = f"Issue #{issue}: {prompt}" if issue else prompt
    inner_cmd = adapter.build_command(
        InvocationSpec(role=role, model_cfg=model_cfg, prompt=full_prompt)
    )

    staged = stage_workspace(root, card, holdout_root=holdout_root)
    try:
        pod_cmd = build_podman_command(root, card, staged, inner_cmd)
        if dry_run:
            typer.echo("DRY-RUN: " + " ".join(pod_cmd))
            return
        if not podman_available():
            typer.echo("ERROR: podman ist lokal nicht installiert.", err=True)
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
    """Führt den kompletten Factory-TÜV (8 Abnahmekriterien) aus."""
    checks = run_selftest(_root(repo_root), allow_no_podman=allow_no_podman)
    failed = False
    for check in checks:
        typer.echo(f"[{check.status:<4}] {check.name} — {check.detail}")
        if check.status == "FAIL":
            failed = True
    if failed:
        raise typer.Exit(code=1)
