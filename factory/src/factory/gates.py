"""Deterministische Tore: Eingangstor (Baseline-Lock), Ticket-Tor und Ausgangstor (Exit Gate)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import yaml

from factory.models import BaselineLock, HoldoutFeedback, HoldoutManifest
from factory.ratchet import evaluate_ratchet
from factory.validate import sha256_file, validate_repo

_OPEN_QUESTIONS_RE = re.compile(
    r"^##\s+Offene\s+Fragen\s*$(.*?)(?:^##\s+|\Z)",
    re.MULTILINE | re.DOTALL,
)


@dataclass
class GateResult:
    gate: str
    ok: bool
    messages: list[str] = field(default_factory=list)
    holdout_feedback: list[HoldoutFeedback] = field(default_factory=list)


def has_open_questions(spec_md_path: Path) -> bool:
    """Prüft, ob der Abschnitt '## Offene Fragen' in specs/spec.md noch Einträge enthält."""
    text = spec_md_path.read_text(encoding="utf-8")
    match = _OPEN_QUESTIONS_RE.search(text)
    if not match:
        return True
    body = match.group(1)
    meaningful = [
        line.strip()
        for line in body.splitlines()
        if line.strip()
        and not line.strip().startswith("<!--")
        and line.strip().lower() not in {"keine.", "keine", "none", "- keine", "- keine."}
    ]
    return len(meaningful) > 0


def run_entry_gate(repo_root: Path, baseline_name: str) -> GateResult:
    """Tor 1 (Eingangstor): Validiert specs/ und friert SHA256-Prüfsummen als baseline.lock.json."""
    report = validate_repo(repo_root)
    if not report.ok:
        return GateResult(gate="entry", ok=False, messages=report.errors)

    spec_md = repo_root / "specs/spec.md"
    if has_open_questions(spec_md):
        return GateResult(
            gate="entry",
            ok=False,
            messages=["specs/spec.md enthält noch offene Fragen — Baseline darf nicht einfrieren."],
        )

    specs_dir = repo_root / "specs"
    file_hashes: dict[str, str] = {}
    for file_path in sorted(p for p in specs_dir.rglob("*") if p.is_file()):
        if file_path.name == "baseline.lock.json":
            continue
        rel = file_path.relative_to(repo_root).as_posix()
        file_hashes[rel] = sha256_file(file_path)

    lock = BaselineLock(
        baseline=baseline_name,
        frozen_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        files=file_hashes,
    )
    lock_path = specs_dir / "baseline.lock.json"
    lock_path.write_text(
        json.dumps(lock.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    return GateResult(
        gate="entry",
        ok=True,
        messages=[f"Baseline '{baseline_name}' eingefroren ({len(file_hashes)} Dateien gehasht)."],
    )


def run_ticket_gate(repo_root: Path) -> GateResult:
    """Tor 2 (Ticket-Tor): Baseline muss eingefroren und unverändert sein; keine offenen Fragen."""
    lock_path = repo_root / "specs/baseline.lock.json"
    if not lock_path.is_file():
        return GateResult(
            gate="ticket",
            ok=False,
            messages=["specs/baseline.lock.json fehlt — zuerst Tor 1 (entry gate) bestehen."],
        )
    report = validate_repo(repo_root)
    if not report.ok:
        return GateResult(gate="ticket", ok=False, messages=report.errors)
    if has_open_questions(repo_root / "specs/spec.md"):
        return GateResult(
            gate="ticket",
            ok=False,
            messages=["specs/spec.md hat noch offene Fragen."],
        )
    return GateResult(gate="ticket", ok=True, messages=["Ticket-Tor grün: Baseline unverändert."])


def filter_holdout_results(
    manifest: HoldoutManifest,
    raw_outcomes: dict[str, tuple[bool, str]],
) -> list[HoldoutFeedback]:
    """Filtert Holdout-Ergebnisse streng auf {test_id, req_ids, status, observed_behavior}."""
    feedback: list[HoldoutFeedback] = []
    for entry in manifest.tests:
        passed, observed = raw_outcomes.get(
            entry.test_id,
            (False, "Test wurde im Ausgangstor nicht ausgeführt."),
        )
        # Niemals Dateipfade oder Stacktraces mit Testcode nach außen durchreichen
        sanitized = observed.splitlines()[0][:240] if observed else ""
        feedback.append(
            HoldoutFeedback(
                test_id=entry.test_id,
                req_ids=entry.req_ids,
                status="passed" if passed else "failed",
                observed_behavior="Bestanden." if passed else sanitized,
            )
        )
    return feedback


def run_exit_gate(
    repo_root: Path,
    *,
    holdout_root: Path | None,
    milestone: str,
    out_dir: Path,
    raw_holdout_outcomes: dict[str, tuple[bool, str]] | None = None,
) -> GateResult:
    """Tor 3 (Ausgangstor): Validierung, Ratchet, Holdout-Filterung und Nachweispaket-Export."""
    messages: list[str] = []
    report = validate_repo(repo_root)
    if not report.ok:
        return GateResult(gate="exit", ok=False, messages=report.errors)

    ratchet_res = evaluate_ratchet(repo_root, {"factory_validate_errors": 0.0})
    if not ratchet_res.ok:
        return GateResult(gate="exit", ok=False, messages=ratchet_res.regressions)

    feedback: list[HoldoutFeedback] = []
    if holdout_root is not None:
        manifest_path = holdout_root / "manifest.yaml"
        if not manifest_path.is_file():
            return GateResult(
                gate="exit",
                ok=False,
                messages=[f"Holdout-Manifest fehlt: {manifest_path}"],
            )
        manifest = HoldoutManifest.model_validate(
            yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        )
        if manifest.tests:
            feedback = filter_holdout_results(manifest, raw_holdout_outcomes or {})
            failed = [item for item in feedback if item.status == "failed"]
            if failed:
                messages.extend(
                    f"Holdout {item.test_id} ({','.join(item.req_ids)}): {item.observed_behavior}"
                    for item in failed
                )
                return GateResult(
                    gate="exit",
                    ok=False,
                    messages=messages,
                    holdout_feedback=feedback,
                )

    out_dir.mkdir(parents=True, exist_ok=True)
    evidence = {
        "milestone": milestone,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "validation_ok": True,
        "ratchet_ok": True,
        "holdout_feedback": [item.model_dump(mode="json") for item in feedback],
    }
    (out_dir / "evidence.json").write_text(
        json.dumps(evidence, indent=2) + "\n",
        encoding="utf-8",
    )
    messages.append(f"Ausgangstor grün; Nachweispaket unter {out_dir / 'evidence.json'} abgelegt.")
    return GateResult(gate="exit", ok=True, messages=messages, holdout_feedback=feedback)
