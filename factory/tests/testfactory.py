from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from factory.adapters import (
    InvocationSpec,
    UsageMetrics,
    detect_auth_expired,
    detect_quota_or_rate_limit,
    get_adapter,
)
from factory.cli import app as cli_app
from factory.config import (
    find_repo_root,
    load_product_profile,
    load_role_cards,
    load_roles_config,
)
from factory.gates import GateResult, has_open_questions
from factory.github import (
    GhResult,
    JournalStep,
    TicketIssue,
    create_slice_issues,
    enable_pr_auto_merge,
    format_execution_journal,
    validate_slices_dag,
)
from factory.loop import StrikeTracker, TicketNode, select_next_ticket
from factory.metrics import (
    StepMetric,
    build_ticket_metric,
    format_kpi_dashboard,
    load_ticket_metrics,
    record_ticket_metric,
)
from factory.models import AdrFrontmatter, HlrFile, RoleModelConfig
from factory.podman import (
    FORBIDDEN_ENV_KEYS,
    StagedWorkspace,
    apply_verified_changes,
    build_podman_command,
    persist_adapter_auth,
    stage_workspace,
)
from factory.selftest import run_selftest
from factory.status import (
    collect_project_snapshot,
    format_mission_control_markdown,
    format_status_text,
    render_dashboard_html,
    write_dashboard_html,
)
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


def test_adapters_build_and_parse(repo_root: Path) -> None:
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

    review_schema_path = repo_root / ".agents/skills/review-pr/schema.json"
    claude_cfg = RoleModelConfig(
        adapter="claude",
        model="sonnet",
        family="claude",
        effort="medium",
        timeout_seconds=300,
    )
    claude_cmd = get_adapter("claude").build_command(
        InvocationSpec(
            role="reviewer",
            model_cfg=claude_cfg,
            prompt="Review",
            schema_path=Path("/workspace/.agents/skills/review-pr/schema.json"),
            schema_json=review_schema_path.read_text(encoding="utf-8"),
        )
    )
    assert claude_cmd[:5] == ["claude", "-p", "--dangerously-skip-permissions", "--model", "sonnet"]
    assert "--no-session-persistence" in claude_cmd
    schema_arg = claude_cmd[claude_cmd.index("--json-schema") + 1]
    parsed_schema = json.loads(schema_arg)
    assert parsed_schema["type"] == "object"
    assert "stage1_spec_ok" in parsed_schema["required"]

    with pytest.raises(ValueError, match="raw JSON"):
        get_adapter("claude").build_command(
            InvocationSpec(
                role="reviewer",
                model_cfg=claude_cfg,
                prompt="Review",
                schema_path=Path("/nonexistent/review-pr/schema.json"),
            )
        )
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

    structured = StrikeTracker(max_strikes=3)
    finding: list[dict[str, object]] = [
        {"rule_or_req": "REQ-0004", "location": "product/parser.go:18"}
    ]
    assert structured.record_findings("GH-9", finding, "First phrasing of error") == (1, False)
    assert structured.record_findings("GH-9", finding, "Completely reworded summary") == (2, False)
    assert structured.record_findings("GH-9", finding, "Third different sentence") == (3, True)


def test_quota_and_rate_limit_detection() -> None:
    assert detect_quota_or_rate_limit("Error: 429 Too Many Requests") is not None
    assert detect_quota_or_rate_limit("Claude usage limit reached. Resets at 02:00 UTC") is not None
    assert detect_quota_or_rate_limit("RESOURCE_EXHAUSTED: quota exceeded") is not None
    assert detect_quota_or_rate_limit("AssertionError: expected 0 got 1") is None
    assert (
        detect_auth_expired("Failed to authenticate: OAuth session expired and could not refresh")
        is not None
    )
    assert detect_auth_expired("AssertionError: expected 0 got 1") is None


def test_adr_date_coercion_and_hlr_non_goals_and_auth_persist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import datetime as dt

    adr = AdrFrontmatter.model_validate(
        {"id": "ADR-0001", "status": "accepted", "date": dt.date(2026, 12, 9)}
    )
    assert adr.date == "2026-12-09"

    hlr = HlrFile.model_validate({"hlr": [], "non_goals": ["No custom separators"]})
    assert hlr.non_goals == ["No custom separators"]

    fake_claude_home = tmp_path / "claude-home"
    monkeypatch.setattr("factory.podman.FACTORY_CLAUDE_HOME", fake_claude_home)
    stage_home = tmp_path / "stage/home"
    creds = stage_home / ".claude/.credentials.json"
    creds.parent.mkdir(parents=True, exist_ok=True)
    creds.write_text('{"rotated": true}\n', encoding="utf-8")
    staged = StagedWorkspace(
        root=tmp_path / "stage",
        ro_mounts=[],
        rw_mounts=[],
        before_hashes={},
        agent_home=stage_home,
    )
    persist_adapter_auth(staged, "claude")
    assert (fake_claude_home / ".claude/.credentials.json").read_text(encoding="utf-8") == (
        '{"rotated": true}\n'
    )

    import socket

    from factory.podman import _copy_without_git

    sock_src = tmp_path / "agy-src"
    (sock_src / ".local/share/keyrings").mkdir(parents=True)
    (sock_src / ".local/share/keyrings/login.keyring").write_text("ok\n", encoding="utf-8")
    (sock_src / ".cache/keyring-xyz").mkdir(parents=True)
    sock_path = sock_src / "control.sock"
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        srv.bind(str(sock_path))
        sock_dst = tmp_path / "agy-dst"
        _copy_without_git(sock_src, sock_dst)
        assert (sock_dst / ".local/share/keyrings/login.keyring").is_file()
        assert not (sock_dst / "control.sock").exists()
        assert not (sock_dst / ".cache").exists()
    finally:
        srv.close()


def test_selftest_host_mode_passes(repo_root: Path) -> None:
    checks = run_selftest(repo_root, allow_no_podman=True)
    failures = [c for c in checks if c.status == "FAIL"]
    assert not failures, f"Selftest failed: {failures}"


def test_selftest_passes_when_baseline_lock_exists(repo_root: Path, tmp_path: Path) -> None:
    from factory.gates import run_entry_gate

    for rel in (
        "AGENTS.md",
        "README.md",
        ".agents",
        "specs",
        "factory/README.md",
        "factory/config",
        "factory/registry",
    ):
        src = repo_root / rel
        dst = tmp_path / rel
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        else:
            shutil.copytree(src, dst, dirs_exist_ok=True)
    (tmp_path / "product").mkdir(parents=True, exist_ok=True)
    (tmp_path / "tests/component").mkdir(parents=True, exist_ok=True)
    if not (tmp_path / "specs/baseline.lock.json").is_file():
        (tmp_path / "specs/hlr.yaml").write_text("hlr: []\n", encoding="utf-8")
        (tmp_path / "specs/requirements.yaml").write_text("requirements: []\n", encoding="utf-8")
        (tmp_path / "specs/glossary.yaml").write_text("terms: []\n", encoding="utf-8")
        (tmp_path / "specs/spec.md").write_text(
            "# Spec\n\n## Open Questions\nNone.\n", encoding="utf-8"
        )
        entry = run_entry_gate(tmp_path, "baseline-1")
        assert entry.ok, entry.messages
    assert (tmp_path / "specs/baseline.lock.json").is_file()

    checks = run_selftest(tmp_path, allow_no_podman=True)
    failures = [c for c in checks if c.status == "FAIL"]
    assert not failures, f"Selftest failed with frozen baseline lock: {failures}"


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

    wrapped_file = tmp_path / "slices-wrapped.json"
    wrapped_file.write_text(
        '{"result": ' + valid_file.read_text(encoding="utf-8").strip() + ', "applied_files": []}\n',
        encoding="utf-8",
    )
    dry_wrapped = create_slice_issues(repo_root, wrapped_file, "baseline-1", dry_run=True)
    assert len(dry_wrapped) == 2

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
            JournalStep(
                "planner",
                "agy",
                "gemini-4-neon-high",
                "ok",
                94.2,
                "Planned vertical slice cleanly",
                input_tokens=32000,
                output_tokens=9500,
            ),
            JournalStep(
                "reviewer",
                "claude",
                "sonnet",
                "ok",
                12.1,
                "Approved with zero findings",
                input_tokens=1400,
                output_tokens=300,
                cost_usd=0.085,
            ),
        ],
        reviewer_verdict="approved",
        auto_merge_status="enabled",
    )
    assert "## Factory Run Summary (Issue #7)" in md
    assert "> [!TIP]" in md
    assert "1 (First-pass)" in md
    assert "1m 46s" in md
    assert "33.4k in / 9.8k out ($0.09)" in md
    assert "`ticket/gh-7`" in md
    assert "`sonnet`" in md
    assert "<details>" in md


def test_central_kpi_metrics_roundtrip_and_dashboard(tmp_path: Path) -> None:
    repo = tmp_path / "demo-repo"
    repo.mkdir()
    metrics_dir = tmp_path / "metrics-store"

    m1 = build_ticket_metric(
        issue_number="1",
        issue_title="First slice",
        outcome="approved",
        attempts=1,
        elapsed_seconds=125.0,
        pr_url="https://github.com/hgn/demo/pull/1",
        steps=[
            StepMetric("planner", "agy", "gemini-4-neon-high", "ok", 45.0, 20000, 4000, 0.0),
            StepMetric("reviewer", "claude", "sonnet", "ok", 15.0, 1000, 500, 0.05),
        ],
    )
    m2 = build_ticket_metric(
        issue_number="2",
        issue_title="Second slice",
        outcome="halt",
        attempts=3,
        elapsed_seconds=240.0,
        pr_url="https://github.com/hgn/demo/pull/2",
        steps=[
            StepMetric("reviewer", "claude", "sonnet", "changes_requested", 20.0, 1200, 600, 0.07),
        ],
    )
    record_ticket_metric(repo, m1, metrics_dir=metrics_dir)
    record_ticket_metric(repo, m2, metrics_dir=metrics_dir)

    loaded = load_ticket_metrics(repo, metrics_dir=metrics_dir)
    assert len(loaded) == 2
    assert loaded[0].first_pass is True
    assert loaded[1].first_pass is False

    dash = format_kpi_dashboard("demo-repo", loaded)
    assert "# Factory KPI Dashboard (demo-repo)" in dash
    assert "| 2 | 1 | 50% | 50% | 2.0 |" in dash
    assert "$0.12" in dash
    assert "`planner`" in dash
    assert "`reviewer`" in dash


def test_role_schema_roundtrips_through_adapters(repo_root: Path) -> None:
    agy = get_adapter("agy")
    claude = get_adapter("claude")

    plan_schema = repo_root / ".agents/skills/plan-ticket/schema.json"
    plan_json = json.dumps(
        {
            "role": "planner",
            "status": "ok",
            "summary": "Add parser tracer bullet",
            "req_ids": ["REQ-0001"],
            "red_tests": ["product/parser_test.go::TestParseValid"],
            "product_edits": ["product/parser.go"],
            "verify_commands": ["go test ./..."],
            "risks": ["edge-case unicode"],
        }
    )
    plan_res, _ = agy.parse_output_with_usage("planner", plan_json, schema_path=plan_schema)
    plan_dump = plan_res.model_dump(mode="json")
    assert plan_dump["red_tests"] == ["product/parser_test.go::TestParseValid"]
    assert plan_dump["product_edits"] == ["product/parser.go"]
    assert plan_dump["verify_commands"] == ["go test ./..."]

    impl_schema = repo_root / ".agents/skills/implement-ticket/schema.json"
    impl_json = json.dumps(
        {
            "role": "implementer",
            "status": "ok",
            "kind": "handoff",
            "summary": "Implemented parser slice with green tests",
            "req_ids": ["REQ-0001"],
            "changed_files": ["product/parser.go", "product/parser_test.go"],
        }
    )
    impl_res = agy.parse_output("implementer", impl_json, schema_path=impl_schema)
    assert impl_res.status == "ok"
    assert impl_res.changed_files == ["product/parser.go", "product/parser_test.go"]

    review_schema = repo_root / ".agents/skills/review-pr/schema.json"
    claude_wrapper = json.dumps(
        {
            "type": "result",
            "subtype": "success",
            "total_cost_usd": 0.0123,
            "usage": {"input_tokens": 1800, "output_tokens": 420},
            "structured_output": {
                "role": "reviewer",
                "status": "changes_requested",
                "kind": "review",
                "stage1_spec_ok": True,
                "stage2_quality_ok": False,
                "summary": "One minor cleanup needed",
                "req_ids": ["REQ-0001"],
                "findings": [
                    {
                        "id": "F-1",
                        "stage": "code-quality",
                        "severity": "minor",
                        "location": "product/parser.go:12",
                        "rule_or_req": "03-style",
                        "expected": "Check error return",
                        "actual": "Ignored error",
                    }
                ],
            },
        }
    )
    rev_res, rev_usage = claude.parse_output_with_usage(
        "reviewer", claude_wrapper, schema_path=review_schema
    )
    rev_dump = rev_res.model_dump(mode="json")
    assert rev_dump["stage1_spec_ok"] is True
    assert rev_dump["stage2_quality_ok"] is False
    assert rev_usage.format_compact() == "1800in/420out $0.0123"

    with pytest.raises(ValueError, match="missing required field 'red_tests'"):
        agy.parse_output(
            "planner",
            json.dumps({"role": "planner", "status": "ok", "summary": "incomplete"}),
            schema_path=plan_schema,
        )

    with pytest.raises(ValueError, match="unexpected field 'bogus'"):
        agy.parse_output(
            "implementer",
            json.dumps(
                {
                    "role": "implementer",
                    "status": "ok",
                    "kind": "handoff",
                    "summary": "extra field test",
                    "req_ids": ["REQ-0001"],
                    "bogus": 123,
                }
            ),
            schema_path=impl_schema,
        )


def test_enable_pr_auto_merge_surfaces_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fake_fail(args: list[str], cwd: Path) -> GhResult:
        del args, cwd
        return GhResult(ok=False, stdout="", stderr="Auto merge is not allowed for this repository")

    monkeypatch.setattr("factory.github._run_gh", fake_fail)
    ok, detail = enable_pr_auto_merge(tmp_path, "https://github.com/hgn/tracewerk/pull/1")
    assert ok is False
    assert "Auto merge is not allowed" in detail


def test_dispatch_workflow_wires_ticket_and_run_modes(repo_root: Path) -> None:
    wf = (repo_root / ".github/workflows/dispatch.yml").read_text(encoding="utf-8")
    assert "factory ticket --issue" in wf
    assert "--prompt" in wf
    assert "pull-requests: write" in wf


def test_language_agnostic_product_profiles_go_and_typescript(
    repo_root: Path, tmp_path: Path
) -> None:
    def clone_base(target: Path) -> None:
        for rel in (
            "AGENTS.md",
            "README.md",
            ".agents",
            "specs",
            "factory/README.md",
            "factory/config",
            "factory/registry",
        ):
            src = repo_root / rel
            dst = target / rel
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
            else:
                shutil.copytree(src, dst, dirs_exist_ok=True)

    go_repo = tmp_path / "go-cli"
    clone_base(go_repo)
    (go_repo / "product/parser_test.go").parent.mkdir(parents=True, exist_ok=True)
    (go_repo / "product/parser_test.go").write_text("package main\n", encoding="utf-8")
    (go_repo / "tests/component/cli_smoke_test.go").parent.mkdir(parents=True, exist_ok=True)
    (go_repo / "tests/component/cli_smoke_test.go").write_text("package comp\n", encoding="utf-8")
    (go_repo / "factory/config/product.toml").write_text(
        '[product]\nname = "go-cli"\nlanguage = "go"\nartifact = "product/bin/cli"\n\n'
        '[commands]\nbuild = ["go", "build", "-o", "product/bin/cli", "./product"]\n'
        'unit_test = ["go", "test", "./product/..."]\n'
        'component_test = ["go", "test", "./tests/component/..."]\n'
        'holdout_test = ["go", "test", "./holdout/..."]\n'
        'lint = ["golangci-lint", "run"]\n',
        encoding="utf-8",
    )
    go_report = validate_repo(go_repo)
    assert go_report.ok, f"Go product failed validation: {go_report.errors}"
    go_profile = load_product_profile(go_repo)
    assert go_profile.product.language == "go"
    assert go_profile.commands.unit_test == ["go", "test", "./product/..."]

    ts_repo = tmp_path / "ts-svc"
    clone_base(ts_repo)
    (ts_repo / "product/src/user_service.test.ts").parent.mkdir(parents=True, exist_ok=True)
    (ts_repo / "product/src/user_service.test.ts").write_text("export {};\n", encoding="utf-8")
    (ts_repo / "factory/config/product.toml").write_text(
        '[product]\nname = "ts-svc"\nlanguage = "typescript"\n'
        'artifact = "product/dist/index.js"\n\n'
        '[commands]\nbuild = ["npm", "run", "build"]\n'
        'unit_test = ["npm", "test"]\n'
        'component_test = ["npm", "run", "test:component"]\n'
        'holdout_test = ["npm", "run", "test:e2e"]\n'
        'lint = ["npm", "run", "lint"]\n',
        encoding="utf-8",
    )
    ts_report = validate_repo(ts_repo)
    assert ts_report.ok, f"TypeScript product failed validation: {ts_report.errors}"
    assert load_product_profile(ts_repo).product.language == "typescript"

    (ts_repo / "specs/bad_spec.md").write_text("# Bad\n", encoding="utf-8")
    bad_report = validate_repo(ts_repo)
    assert not bad_report.ok
    assert any("specs/bad_spec.md" in err for err in bad_report.errors)


def test_ticket_halts_and_posts_journal_on_step_runtime_error(
    monkeypatch: pytest.MonkeyPatch, repo_root: Path, tmp_path: Path
) -> None:
    halt_calls: list[tuple[str, str, str, str | None]] = []
    pr_updates: list[tuple[str, str]] = []
    pr_comments: list[tuple[str, str]] = []

    monkeypatch.setattr("factory.metrics.FACTORY_METRICS_DIR", tmp_path / "metrics")
    monkeypatch.setattr("factory.cli.sync_kpi_dashboard_issue", lambda _r, _md: "https://kpi")
    monkeypatch.setattr("factory.cli.run_ticket_gate", lambda _r: GateResult("ticket", True, []))
    monkeypatch.setattr(
        "factory.cli.fetch_issue",
        lambda _r, n: TicketIssue(number=n, title="[SLICE] Demo", body="Do demo", labels=()),
    )
    monkeypatch.setattr("factory.cli.set_issue_status", lambda _r, _n, _s: None)
    monkeypatch.setattr(
        "factory.cli.commit_and_open_ticket_pr",
        lambda _r, **_kw: "https://github.com/hgn/tracewerk/pull/42",
    )

    def fake_halt(
        _r: Path,
        issue_number: str,
        sender: str,
        reason: str,
        *,
        journal_md: str | None = None,
    ) -> None:
        halt_calls.append((issue_number, sender, reason, journal_md))

    def fake_pr_update(_r: Path, pr_url: str, body: str) -> GhResult:
        pr_updates.append((pr_url, body))
        return GhResult(ok=True, stdout="", stderr="")

    def fake_pr_comment(_r: Path, pr_url: str, body: str) -> GhResult:
        pr_comments.append((pr_url, body))
        return GhResult(ok=True, stdout="", stderr="")

    def fake_execute(
        _root: Path,
        role: str,
        _prompt: str,
        **_kw: object,
    ) -> tuple[dict[str, object], list[str], UsageMetrics]:
        if role == "planner":
            return {"status": "ok", "summary": "planned slice"}, [], UsageMetrics()
        if role == "implementer":
            return (
                {"status": "ok", "summary": "built slice"},
                ["product/app.py"],
                UsageMetrics(),
            )
        msg = "role 'reviewer' exceeded timeout (600s)."
        raise RuntimeError(msg)

    monkeypatch.setattr("factory.cli.mark_issue_halt", fake_halt)
    monkeypatch.setattr("factory.cli.update_pr_body", fake_pr_update)
    monkeypatch.setattr("factory.cli.post_pr_comment", fake_pr_comment)
    monkeypatch.setattr("factory.cli._execute_role", fake_execute)

    runner = CliRunner()
    res = runner.invoke(cli_app, ["ticket", "--issue", "42", "--repo-root", str(repo_root)])
    assert res.exit_code == 2
    assert len(halt_calls) == 1
    issue_nr, sender, reason, journal = halt_calls[0]
    assert issue_nr == "42"
    assert sender == "reviewer"
    assert "exceeded timeout" in reason
    assert journal is not None
    assert "1. Plan" in journal
    assert "2. Implement" in journal
    assert "3. Review" in journal
    assert "| Error |" in journal
    assert len(pr_updates) == 1
    assert pr_updates[0][0].endswith("/pull/42")
    assert len(pr_comments) == 1


def test_mission_control_status_mermaid_and_html_dashboard(
    repo_root: Path, tmp_path: Path
) -> None:
    snap = collect_project_snapshot(
        repo_root,
        include_github=False,
        metrics_dir=tmp_path / "metrics",
    )
    txt = format_status_text(snap)
    assert "FACTORY STATUS:" in txt
    assert "NEXT ACTION:" in txt
    assert "RUN:" in txt

    mc_md = format_mission_control_markdown(snap)
    assert "# Factory Mission Control" in mc_md
    assert "```mermaid" in mc_md
    assert "flowchart LR" in mc_md

    html_doc = render_dashboard_html(snap)
    assert "<!doctype html>" in html_doc
    assert "Slice Kanban Board" in html_doc
    assert "Requirements Traceability" in html_doc

    out = write_dashboard_html(repo_root, snap, out_file=tmp_path / "dash.html")
    assert out.is_file()
    assert "Factory Mission Control" in out.read_text(encoding="utf-8")
