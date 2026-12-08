"""Rootless-Podman-Isolation: .git-freies Staging, Mount-Matrix und Diff-Prüfung."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from factory.config import load_budgets_config
from factory.models import RoleCard
from factory.validate import sha256_file, validate_changed_paths

FORBIDDEN_ENV_KEYS: tuple[str, ...] = (
    "GH_TOKEN",
    "GITHUB_TOKEN",
    "SSH_AUTH_SOCK",
    "GIT_ASKPASS",
)


@dataclass(frozen=True)
class StagedWorkspace:
    root: Path
    ro_mounts: list[tuple[Path, str]]
    rw_mounts: list[tuple[Path, str]]
    before_hashes: dict[str, str]


def _copy_without_git(src: Path, dst: Path) -> None:
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"),
        dirs_exist_ok=True,
    )


def _snapshot_tree_hashes(base: Path, rel_root: str) -> dict[str, str]:
    hashes: dict[str, str] = {}
    if not base.exists():
        return hashes
    if base.is_file():
        hashes[rel_root] = sha256_file(base)
        return hashes
    for file_path in sorted(p for p in base.rglob("*") if p.is_file()):
        rel = f"{rel_root}/{file_path.relative_to(base).as_posix()}"
        hashes[rel] = sha256_file(file_path)
    return hashes


def stage_workspace(
    repo_root: Path,
    card: RoleCard,
    *,
    holdout_root: Path | None = None,
    staging_parent: Path | None = None,
) -> StagedWorkspace:
    """Erstellt ein .git-freies, rollen-spezifisches Staging-Verzeichnis auf dem Host."""
    stage_dir = Path(tempfile.mkdtemp(prefix=f"factory-{card.role}-", dir=staging_parent))
    ro_mounts: list[tuple[Path, str]] = []
    rw_mounts: list[tuple[Path, str]] = []
    before_hashes: dict[str, str] = {}

    def resolve_source(rel: str) -> Path:
        if rel == "holdout" or rel.startswith("holdout/"):
            if holdout_root is None:
                msg = f"Rolle '{card.role}' benötigt holdout_root für Mount '{rel}'."
                raise ValueError(msg)
            return holdout_root if rel == "holdout" else holdout_root / rel.removeprefix("holdout/")
        return repo_root / rel

    # Immer nur erlaubte RO-Pfade kopieren (ohne .git)
    for rel in card.mount_ro:
        src = resolve_source(rel)
        if not src.exists():
            continue
        dst = stage_dir / "ro" / rel
        _copy_without_git(src, dst)
        ro_mounts.append((dst, f"/workspace/{rel}"))

    # Always mount AGENTS.md and .agents read-only so the agent knows its contract
    agents_md = repo_root / "AGENTS.md"
    if agents_md.is_file():
        dst = stage_dir / "meta/AGENTS.md"
        _copy_without_git(agents_md, dst)
        ro_mounts.append((dst, "/workspace/AGENTS.md"))

    # Least-Privilege-.agents-Mount: nur globale Regeln, eigene Rollenkarte & eigene Skills
    rules_dir = repo_root / ".agents/rules"
    if rules_dir.is_dir():
        dst = stage_dir / "meta/.agents/rules"
        _copy_without_git(rules_dir, dst)

    role_md = repo_root / f".agents/roles/{card.role}.md"
    if role_md.is_file():
        dst = stage_dir / f"meta/.agents/roles/{card.role}.md"
        _copy_without_git(role_md, dst)

    for skill in card.skills:
        skill_dir = repo_root / ".agents/skills" / skill
        if skill_dir.is_dir():
            dst = stage_dir / "meta/.agents/skills" / skill
            _copy_without_git(skill_dir, dst)

    meta_agents = stage_dir / "meta/.agents"
    if meta_agents.is_dir():
        ro_mounts.append((meta_agents, "/workspace/.agents"))

    # Erlaubte RW-Pfade kopieren und Vorher-Hashes sichern
    for rel in card.mount_rw:
        src = resolve_source(rel)
        dst = stage_dir / "rw" / rel
        if src.exists():
            _copy_without_git(src, dst)
        else:
            dst.mkdir(parents=True, exist_ok=True)
        rw_mounts.append((dst, f"/workspace/{rel}"))
        before_hashes.update(_snapshot_tree_hashes(dst, rel))

    return StagedWorkspace(
        root=stage_dir,
        ro_mounts=ro_mounts,
        rw_mounts=rw_mounts,
        before_hashes=before_hashes,
    )


def build_podman_command(
    repo_root: Path,
    card: RoleCard,
    staged: StagedWorkspace,
    inner_cmd: list[str],
    *,
    image: str | None = None,
    extra_env: dict[str, str] | None = None,
) -> list[str]:
    """Baut das gehärtete `podman run`-Kommando strikt ohne GH_TOKEN und ohne .git."""
    budgets = load_budgets_config(repo_root)
    chosen_image = image or (
        budgets.container.image_verify if card.network == "none" else budgets.container.image_agent
    )

    cmd: list[str] = [
        "podman",
        "run",
        "--rm",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=512m",
        f"--memory={budgets.container.memory_limit}",
        f"--cpus={budgets.container.cpu_limit}",
        f"--pids-limit={budgets.container.pids_limit}",
        "--workdir",
        "/workspace",
    ]

    if card.network == "none":
        cmd.append("--network=none")

    for host_path, container_path in staged.ro_mounts:
        cmd.extend(["-v", f"{host_path}:{container_path}:ro"])

    for host_path, container_path in staged.rw_mounts:
        cmd.extend(["-v", f"{host_path}:{container_path}:rw"])

    for key, val in (extra_env or {}).items():
        if key in FORBIDDEN_ENV_KEYS:
            msg = f"Verbotene Umgebungsvariable darf nicht in Container gereicht werden: {key}"
            raise PermissionError(msg)
        cmd.extend(["-e", f"{key}={val}"])

    cmd.append(chosen_image)
    cmd.extend(inner_cmd)
    return cmd


def collect_staged_changes(staged: StagedWorkspace, card: RoleCard) -> list[str]:
    """Ermittelt alle geänderten, neuen oder gelöschten relativen Pfade im RW-Staging."""
    after_hashes: dict[str, str] = {}
    for host_path, container_path in staged.rw_mounts:
        rel_root = container_path.removeprefix("/workspace/")
        after_hashes.update(_snapshot_tree_hashes(host_path, rel_root))

    all_keys = sorted(set(staged.before_hashes) | set(after_hashes))
    return [k for k in all_keys if staged.before_hashes.get(k) != after_hashes.get(k)]


def apply_verified_changes(
    repo_root: Path,
    card: RoleCard,
    staged: StagedWorkspace,
    *,
    holdout_root: Path | None = None,
) -> list[str]:
    """Übernimmt Änderungen aus dem Staging erst nach harter Pfadschutz-Prüfung."""
    changed = collect_staged_changes(staged, card)
    violations = validate_changed_paths(repo_root, card.role, changed)
    if violations:
        msg = "Pfadschutz-Verletzung beim Zurückspielen:\n" + "\n".join(violations)
        raise PermissionError(msg)

    for rel in changed:
        if rel == "holdout" or rel.startswith("holdout/"):
            if holdout_root is None:
                msg = "holdout_root fehlt beim Zurückspielen."
                raise ValueError(msg)
            sub = rel.removeprefix("holdout/")
            src = staged.root / "rw" / rel
            dst = holdout_root / sub
        else:
            src = staged.root / "rw" / rel
            dst = repo_root / rel

        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        elif dst.is_file():
            dst.unlink()
    return changed


def podman_available() -> bool:
    if shutil.which("podman") is None:
        return False
    proc = subprocess.run(["podman", "--version"], capture_output=True, text=True, check=False)
    return proc.returncode == 0
