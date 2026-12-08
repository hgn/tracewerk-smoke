from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from factory.adapters import InvocationSpec, get_adapter
from factory.config import find_repo_root, load_role_cards, load_roles_config
from factory.gates import has_open_questions
from factory.github import (
    JournalStep,
    create_slice_issues,
    format_execution_journal,
    validate_slices_dag,
)
from factory.loop import StrikeTracker, TicketNode, select_next_ticket
from factory.models import RoleModelConfig
from factory.podman import (
    FORBIDDEN_ENV_KEYS,
    apply_verified_changes,
    build_podman_command,
    stage_workspace,
)
from factory.selftest import run_selftest
from factory.validate import validate_changed_paths, validate_repo


@pytest.fixture()
def repo_root() -> Path:
    return find_repo_root(Path(__file__).resolve())


def test_repo_validates_cleanly(repo_root: Path) -> None:
    report = validate_repo(repo_root)
    assert report.ok, f"Validation errors: {report.errors}"
    assert report.checked_files > 10


def test_model_independence_enforced(repo_root: Path) -> None:
    roles_cfg = load_roles_config(repo_root)
    for author, verifier in roles_cfg.distinct_pairs:
        assert roles_cfg.roles[author].family != roles_cfg.roles[verifier].family
        assert roles_cfg.roles[author].model != roles_cfg.roles[verifier].model


def test_adapters_build_and_parse() -> None:
    cfg = RoleModelConfig(
        adapter="agy",
        model="gemini-4-neon-high",
        family="gemini",
        effort="high",
        timeout_seconds=300,
    )
    spec = InvocationSpec(role="implementer", model_cfg=cfg, prompt="Test")

    agy = get_adapter("agy")
    cmd = agy.build_command(spec)
    assert cmd[:4] == [
        "agy",
        "--dangerously-skip-permissions",
        "--model",
        "gemini-4-neon-high",
    ]
    assert cmd[-2:] == ["--print", "Test"]
    res = agy.parse_output(
        "implementer",
        '{"status": "ok", "kind": "handoff", "summary": "done", "req_ids": ["REQ-0001"]}',
    )
    assert res.role == "implementer"
    assert res.status == "ok"

    claude_cmd = get_adapter("claude").build_command(
        InvocationSpec(
            role="reviewer",
            model_cfg=RoleModelConfig(
                adapter="claude",
                model="sonnet",
                family="claude",
                effort="medium",
                timeout_seconds=300,
            ),
            prompt="Review",
            schema_path=Path("/workspace/.agents/skills/review-pr/schema.json"),
        )
    )
    assert claude_cmd[:5] == ["claude", "-p", "--dangerously-skip-permissions", "--model", "sonnet"]
    assert "--no-session-persistence" in claude_cmd
    assert "--json-schema" in claude_cmd
    assert get_adapter("codex").build_command(spec)[0] == "codex"


def test_podman_staging_forbids_secrets_and_protects_paths(repo_root: Path) -> None:
    cards = load_role_cards(repo_root)
    impl = cards["implementer"]
    staged = stage_workspace(repo_root, impl)
    try:
        for secret_key in FORBIDDEN_ENV_KEYS:
            with pytest.raises(PermissionError):
                build_podman_command(
                    repo_root,
                    impl,
                    staged,
                    ["true"],
                    extra_env={secret_key: "leak"},
                )

        violations = validate_changed_paths(repo_root, "implementer", ["specs/hlr.yaml"])
        assert len(violations) == 1
        assert validate_changed_paths(repo_root, "implementer", ["product/foo.py"]) == []
    finally:
        shutil.rmtree(staged.root, ignore_errors=True)


def test_apply_verified_changes_only_touches_product(repo_root: Path, tmp_path: Path) -> None:
    for rel in ("AGENTS.md", ".agents", "specs", "factory/config", "factory/registry"):
        src = repo_root / rel
        dst = tmp_path / rel
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        else:
            shutil.copytree(src, dst, dirs_exist_ok=True)
    (tmp_path / "product").mkdir(parents=True, exist_ok=True)
    (tmp_path / "tests/component").mkdir(parents=True, exist_ok=True)

    card = load_role_cards(tmp_path)["implementer"]
    staged = stage_workspace(tmp_path, card)
    try:
        (staged.root / "rw/product/hello.txt").write_text("hi\n", encoding="utf-8")
        applied = apply_verified_changes(tmp_path, card, staged)
        assert applied == ["product/hello.txt"]
        assert (tmp_path / "product/hello.txt").read_text(encoding="utf-8") == "hi\n"
    finally:
        shutil.rmtree(staged.root, ignore_errors=True)


def test_open_questions_detection(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text("# Spec\n\n## Open Questions\nNone.\n", encoding="utf-8")
    assert not has_open_questions(spec)

    spec.write_text("# Spec\n\n## Open Questions\n- Which format?\n", encoding="utf-8")
    assert has_open_questions(spec)


def test_loop_dependency_and_strikes() -> None:
    t1 = TicketNode(id="GH-1", status="open", depends_on=())
    t2 = TicketNode(id="GH-2", status="open", depends_on=("GH-1",))
    assert select_next_ticket([t2, t1]) == t1

    tracker = StrikeTracker(max_strikes=3)
    assert tracker.record("GH-1", "fail A") == (1, False)
    assert tracker.record("GH-1", "fail A") == (2, False)
    assert tracker.record("GH-1", "fail A") == (3, True)


def test_selftest_host_mode_passes(repo_root: Path) -> None:
    checks = run_selftest(repo_root, allow_no_podman=True)
    failures = [c for c in checks if c.status == "FAIL"]
    assert not failures, f"Selftest failed: {failures}"


def test_create_slice_issues_validates_dag_and_dry_run(repo_root: Path, tmp_path: Path) -> None:
    valid_file = tmp_path / "slices.json"
    valid_file.write_text(
        '{"slices": ['
        '{"slug": "tracer", "title": "Tracer bullet", "req_ids": ["REQ-0001"], '
        '"depends_on": [], "acceptance_criteria": ["exits 0"], '
        '"test_seam": "CLI", "allowed_paths": ["product/src"]},'
        '{"slug": "next", "title": "Second slice", "req_ids": ["REQ-0002"], '
        '"depends_on": ["tracer"], "acceptance_criteria": ["parses file"], '
        '"test_seam": "CLI", "allowed_paths": ["product/src"]}'
        "]}\n",
        encoding="utf-8",
    )
    dry = create_slice_issues(repo_root, valid_file, "baseline-1", dry_run=True)
    assert len(dry) == 2
    assert "tracer" in dry[0]

    cycle_errors = validate_slices_dag(
        [
            {"slug": "a", "depends_on": ["b"]},
            {"slug": "b", "depends_on": ["a"]},
        ]
    )
    assert any("Cycle" in err for err in cycle_errors)


def test_execution_journal_format() -> None:
    md = format_execution_journal(
        "7",
        "ticket/gh-7",
        1,
        ["product/src/app.py"],
        [
            JournalStep("planner", "agy", "gemini-4-neon-high", "ok", 4.2, "planned"),
            JournalStep("reviewer", "claude", "sonnet", "ok", 3.1, "approved"),
        ],
    )
    assert "### Execution Journal" in md
    assert "`ticket/gh-7`" in md
    assert "4.2s" in md
    assert "`claude` / `sonnet`" in md
