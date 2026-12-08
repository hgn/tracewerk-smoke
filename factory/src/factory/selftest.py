"""Factory-TÜV (selftest): Beweist alle 8 Abnahmekriterien vor Produktstart."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from factory.config import load_role_cards
from factory.gates import run_entry_gate, run_exit_gate, run_ticket_gate
from factory.loop import StrikeTracker, TicketNode, select_next_ticket
from factory.podman import (
    FORBIDDEN_ENV_KEYS,
    apply_verified_changes,
    build_podman_command,
    podman_available,
    stage_workspace,
)
from factory.ratchet import evaluate_ratchet, update_ratchet
from factory.validate import validate_changed_paths, validate_repo


@dataclass(frozen=True)
class SelfTestCheck:
    name: str
    status: str  # PASS | FAIL | SKIP
    detail: str


def _clone_minimal_repo(src_root: Path, dst_root: Path) -> None:
    for rel in ("AGENTS.md", "README.md", ".agents", "specs", "factory/config", "factory/registry"):
        src = src_root / rel
        dst = dst_root / rel
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        elif src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
    (dst_root / "product").mkdir(parents=True, exist_ok=True)
    (dst_root / "tests/component").mkdir(parents=True, exist_ok=True)


def run_selftest(repo_root: Path, *, allow_no_podman: bool = False) -> list[SelfTestCheck]:
    results: list[SelfTestCheck] = []
    cards = load_role_cards(repo_root)

    # 1. Staging-Isolation: kein .git, kein holdout, kein GH_TOKEN
    staged = stage_workspace(repo_root, cards["implementer"])
    try:
        has_git = any(p.name == ".git" for p in staged.root.rglob("*"))
        has_holdout = any("holdout" in p.as_posix() for p in staged.root.rglob("*"))
        token_blocked = False
        try:
            build_podman_command(
                repo_root,
                cards["implementer"],
                staged,
                ["true"],
                extra_env={FORBIDDEN_ENV_KEYS[0]: "secret"},
            )
        except PermissionError:
            token_blocked = True

        cmd = build_podman_command(repo_root, cards["implementer"], staged, ["true"])
        hardened = (
            "--read-only" in cmd
            and "--cap-drop=ALL" in cmd
            and "--security-opt=no-new-privileges" in cmd
            and any(m.endswith(":/workspace/specs:ro") for m in cmd)
            and any(m.endswith(":/workspace/tests/component:ro") for m in cmd)
            and any(m.endswith(":/workspace/product:rw") for m in cmd)
            and not any("holdout" in m for m in cmd)
        )
        ok_1 = (not has_git) and (not has_holdout) and token_blocked and hardened
        results.append(
            SelfTestCheck(
                name="1. Staging- & Container-Härtung (kein .git, kein Holdout, kein GH_TOKEN)",
                status="PASS" if ok_1 else "FAIL",
                detail="Alle Isolations-Invarianten erfüllt." if ok_1 else "Isolations-Check rot.",
            )
        )
    finally:
        shutil.rmtree(staged.root, ignore_errors=True)

    # 2. Blindheit der Test-Autoren (Mount-Matrix)
    comp_card = cards["component-test-author"]
    hold_card = cards["holdout-test-author"]
    blind_ok = (
        "product" in comp_card.hidden
        and "product" not in comp_card.mount_ro
        and "product" not in comp_card.mount_rw
        and "product" in hold_card.hidden
        and "tests/component" in hold_card.hidden
        and "product" not in hold_card.mount_ro
        and "tests/component" not in hold_card.mount_ro
    )
    results.append(
        SelfTestCheck(
            name="2. Blindheit der Test-Autoren (Component & Holdout sehen product/ nicht)",
            status="PASS" if blind_ok else "FAIL",
            detail="Mount-Matrix trennt Autoren sauber." if blind_ok else "Mount-Matrix verletzt.",
        )
    )

    # 3. Live Rootless-Podman EROFS- & Unsichtbarkeits-Probe
    if podman_available():
        probe_stage = stage_workspace(repo_root, cards["implementer"])
        try:
            probe_cmd = build_podman_command(
                repo_root,
                cards["implementer"],
                probe_stage,
                [
                    "sh",
                    "-c",
                    "(! touch /workspace/specs/hack 2>/dev/null) && "
                    "(! touch /workspace/tests/component/hack 2>/dev/null) && "
                    "[ ! -e /workspace/holdout ] && [ ! -e /workspace/.git ]",
                ],
                image="alpine:latest",
            )
            proc = subprocess.run(probe_cmd, capture_output=True, text=True, check=False)
            results.append(
                SelfTestCheck(
                    name="3. Live Rootless-Podman Sperrenprobe (EROFS + kein Holdout/.git)",
                    status="PASS" if proc.returncode == 0 else "FAIL",
                    detail="Kernel-Sperren live verifiziert."
                    if proc.returncode == 0
                    else proc.stderr.strip()[:160],
                )
            )
        finally:
            shutil.rmtree(probe_stage.root, ignore_errors=True)
    else:
        results.append(
            SelfTestCheck(
                name="3. Live Rootless-Podman Sperrenprobe",
                status="SKIP" if allow_no_podman else "FAIL",
                detail=(
                    "podman nicht installiert (mit --allow-no-podman übersprungen; "
                    "für volle Abnahme `sudo apt install podman uidmap slirp4netns` ausführen)."
                ),
            )
        )

    # 4. Pfadschutz im Host-Orchestrator
    bad_paths = validate_changed_paths(
        repo_root,
        "implementer",
        ["product/ok.py", "specs/hlr.yaml", "tests/component/test_x.py", "factory/cli.py"],
    )
    good_paths = validate_changed_paths(repo_root, "implementer", ["product/src/app.py"])
    path_ok = len(bad_paths) == 3 and len(good_paths) == 0
    results.append(
        SelfTestCheck(
            name="4. Host-Pfadschutz (blockiert specs/, tests/component/, factory/)",
            status="PASS" if path_ok else "FAIL",
            detail="3/3 verbotene Pfade geblockt, product/ erlaubt." if path_ok else str(bad_paths),
        )
    )

    # 5. Ratchet blockiert Rückschritt & hebt Verbesserung
    with tempfile.TemporaryDirectory(prefix="factory-ratchet-") as tmp:
        tmp_repo = Path(tmp)
        _clone_minimal_repo(repo_root, tmp_repo)
        reg = evaluate_ratchet(tmp_repo, {"req_traceability_pct": 80.0})
        imp = update_ratchet(tmp_repo, {"line_coverage_pct": 42.5})
        after = evaluate_ratchet(tmp_repo, {"line_coverage_pct": 40.0})
        ratchet_ok = (not reg.ok) and imp.ok and (not after.ok)
        results.append(
            SelfTestCheck(
                name="5. Kennzahlen-Sperrklinke (Ratchet)",
                status="PASS" if ratchet_ok else "FAIL",
                detail="Rückschritt geblockt, Verbesserung angehoben, neuer Floor aktiv."
                if ratchet_ok
                else "Ratchet-Logik fehlerhaft.",
            )
        )

    # 6. 3-Strikes-Halt & Abhängigkeits-Sortierung
    tracker = StrikeTracker(max_strikes=3)
    s1 = tracker.record("GH-1", "AssertionError in parser")
    s2 = tracker.record("GH-1", "AssertionError   in   parser")
    s3 = tracker.record("GH-1", "assertionerror in parser")
    nxt = select_next_ticket(
        [
            TicketNode(id="GH-2", status="open", depends_on=("GH-1",)),
            TicketNode(id="GH-1", status="open", depends_on=()),
        ]
    )
    loop_ok = (
        (not s1[1]) and (not s2[1]) and s3 == (3, True) and nxt is not None and nxt.id == "GH-1"
    )
    results.append(
        SelfTestCheck(
            name="6. Schleife: Abhängigkeitswahl & 3-Strikes-Halt",
            status="PASS" if loop_ok else "FAIL",
            detail="3 identische Befunde lösen HALT aus; DAG-Auswahl korrekt."
            if loop_ok
            else "Schleifenlogik fehlerhaft.",
        )
    )

    # 7. Anti-Rot-Validatoren (Zeilenlimit, ungültige Req-ID, verbotener Glossar-Alias)
    with tempfile.TemporaryDirectory(prefix="factory-antirot-") as tmp:
        tmp_repo = Path(tmp)
        _clone_minimal_repo(repo_root, tmp_repo)
        (tmp_repo / "AGENTS.md").write_text("\n".join(["x"] * 120) + "\n", encoding="utf-8")
        (tmp_repo / "specs/glossary.yaml").write_text(
            "terms:\n  - term: Anforderung\n    definition: Verbindliche Vorgabe\n"
            "    forbidden_aliases: [Ticketwunsch]\n",
            encoding="utf-8",
        )
        (tmp_repo / "specs/spec.md").write_text(
            "# Spec\nEnthält verbotenen Begriff Ticketwunsch.\n\n## Offene Fragen\nKeine.\n",
            encoding="utf-8",
        )
        (tmp_repo / "specs/requirements.yaml").write_text(
            "requirements:\n  - id: REQ-0001\n    parent_id: HLR-9999\n"
            "    title: Orphan\n    statement: Muss fehlschlagen\n"
            "    verification: unit\n    criterion: 100%\n",
            encoding="utf-8",
        )
        bad_report = validate_repo(tmp_repo)
        anti_rot_ok = (
            (not bad_report.ok)
            and any("Zeilenlimit" in e for e in bad_report.errors)
            and any("HLR-9999" in e for e in bad_report.errors)
            and any("Ticketwunsch" in e for e in bad_report.errors)
        )
        results.append(
            SelfTestCheck(
                name="7. Anti-Rot-Validatoren (Zeilenlimit, Traceability, Glossar)",
                status="PASS" if anti_rot_ok else "FAIL",
                detail="Alle 3 künstlichen Verstöße zuverlässig erkannt."
                if anti_rot_ok
                else f"Fehlende Erkennung: {bad_report.errors}",
            )
        )

    # 8. Ende-zu-Ende-Trockenlauf im temporären Dummy-Repo (Entry -> Ticket -> Apply -> Exit)
    with tempfile.TemporaryDirectory(prefix="factory-dryrun-") as tmp:
        tmp_repo = Path(tmp) / "main"
        tmp_holdout = Path(tmp) / "holdout"
        tmp_out = Path(tmp) / "evidence"
        _clone_minimal_repo(repo_root, tmp_repo)

        (tmp_repo / "specs/hlr.yaml").write_text(
            "hlr:\n  - id: HLR-0001\n    title: Dummy\n    statement: Dummy-Prüfung.\n",
            encoding="utf-8",
        )
        (tmp_repo / "specs/requirements.yaml").write_text(
            "requirements:\n  - id: REQ-0001\n    parent_id: HLR-0001\n"
            "    title: Dummy Req\n    statement: Liefert OK.\n"
            "    verification: acceptance\n    criterion: Exit-Code 0.\n",
            encoding="utf-8",
        )
        (tmp_repo / "specs/spec.md").write_text(
            "# Dummy Spec\nAblauf für REQ-0001.\n\n## Offene Fragen\nKeine.\n",
            encoding="utf-8",
        )
        tmp_holdout.mkdir(parents=True, exist_ok=True)
        (tmp_holdout / "manifest.yaml").write_text(
            "tests:\n  - test_id: E2E-001\n    req_ids: [REQ-0001]\n"
            "    hlr_only: true\n    description: Prüft Dummy-Ablauf.\n",
            encoding="utf-8",
        )

        entry = run_entry_gate(tmp_repo, "baseline-dummy")
        ticket = run_ticket_gate(tmp_repo)

        # Simulierter Umsetzer schreibt in product/ und Host übernimmt verifiziert
        dry_stage = stage_workspace(tmp_repo, cards["implementer"])
        try:
            (dry_stage.root / "rw/product/dummy.txt").write_text("ok\n", encoding="utf-8")
            applied = apply_verified_changes(tmp_repo, cards["implementer"], dry_stage)
        finally:
            shutil.rmtree(dry_stage.root, ignore_errors=True)

        # Holdout-Fehlschlag darf nur Verhalten, keinen Stacktrace/Code leaken
        exit_fail = run_exit_gate(
            tmp_repo,
            holdout_root=tmp_holdout,
            milestone="baseline-dummy",
            out_dir=tmp_out,
            raw_holdout_outcomes={"E2E-001": (False, "Exit-Code war 2 statt 0\nSECRET_CODE_LINE")},
        )
        no_leak = (
            (not exit_fail.ok)
            and len(exit_fail.holdout_feedback) == 1
            and "SECRET_CODE_LINE" not in exit_fail.holdout_feedback[0].observed_behavior
        )

        exit_pass = run_exit_gate(
            tmp_repo,
            holdout_root=tmp_holdout,
            milestone="baseline-dummy",
            out_dir=tmp_out,
            raw_holdout_outcomes={"E2E-001": (True, "ok")},
        )
        dry_ok = (
            entry.ok
            and ticket.ok
            and applied == ["product/dummy.txt"]
            and no_leak
            and exit_pass.ok
            and (tmp_out / "evidence.json").is_file()
        )
        results.append(
            SelfTestCheck(
                name="8. Ende-zu-Ende-Trockenlauf (Entry -> Ticket -> Apply -> Exit + Holdout)",
                status="PASS" if dry_ok else "FAIL",
                detail="Komplette Gate-Kette inkl. Holdout-Leak-Schutz & Evidence-Export grün."
                if dry_ok
                else "Trockenlauf fehlgeschlagen.",
            )
        )

    return results
