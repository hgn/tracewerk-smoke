"""Deterministische Anti-Rot-, Schema-, Traceability- und Pfadschutz-Validatoren."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from factory.config import (
    load_budgets_config,
    load_role_cards,
    load_roles_config,
    parse_yaml_frontmatter,
)
from factory.models import (
    AdrFrontmatter,
    BaselineLock,
    ErrorClassesRegistry,
    ExperimentsRegistry,
    GlossaryFile,
    HlrFile,
    RequirementsFile,
)


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    checked_files: int = 0

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _check_line_limit(path: Path, max_lines: int, report: ValidationReport) -> None:
    if not path.is_file():
        report.errors.append(f"Pflichtdatei fehlt: {path}")
        return
    report.checked_files += 1
    count = len(path.read_text(encoding="utf-8").splitlines())
    if count > max_lines:
        report.errors.append(f"Zeilenlimit überschritten: {path} hat {count} > {max_lines} Zeilen")


def validate_agents_and_budgets(repo_root: Path, report: ValidationReport) -> None:
    budgets = load_budgets_config(repo_root)
    limits = budgets.line_limits

    _check_line_limit(repo_root / "AGENTS.md", limits.agents_md, report)
    _check_line_limit(repo_root / "README.md", limits.readme_md, report)

    rules_dir = repo_root / ".agents/rules"
    for rule_file in sorted(rules_dir.glob("*.md")):
        _check_line_limit(rule_file, limits.rule_md, report)

    skills_dir = repo_root / ".agents/skills"
    available_skills: set[str] = set()
    for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        skill_md = skill_dir / "SKILL.md"
        _check_line_limit(skill_md, limits.skill_md, report)
        if not skill_md.is_file():
            continue
        try:
            fm, _ = parse_yaml_frontmatter(skill_md)
        except ValueError as exc:
            report.errors.append(str(exc))
            continue
        name = str(fm.get("name", ""))
        desc = str(fm.get("description", "")).strip()
        if name != skill_dir.name:
            report.errors.append(
                f"{skill_md}: Frontmatter name '{name}' != Ordnername '{skill_dir.name}'"
            )
        if not desc:
            report.errors.append(f"{skill_md}: Frontmatter description fehlt")
        available_skills.add(skill_dir.name)

    roles_dir = repo_root / ".agents/roles"
    for role_file in sorted(roles_dir.glob("*.md")):
        _check_line_limit(role_file, limits.role_md, report)

    try:
        role_cards = load_role_cards(repo_root)
        roles_cfg = load_roles_config(repo_root)
    except Exception as exc:
        report.errors.append(f"Rollen-Konfiguration ungültig: {exc}")
        return

    for role_name, card in role_cards.items():
        if role_name not in roles_cfg.roles:
            report.errors.append(f"Rolle '{role_name}' fehlt in factory/config/roles.toml")
        for skill in card.skills:
            if skill not in available_skills:
                report.errors.append(
                    f"Rollenkarte '{role_name}' referenziert fehlenden Skill '{skill}'"
                )

    for cfg_role in roles_cfg.roles:
        if cfg_role not in role_cards:
            report.errors.append(f"roles.toml definiert unbekannte Rolle '{cfg_role}'")

    # Modell-Unabhängigkeit erzwingen (Autor != Prüfer/Test-Autor)
    for author, verifier in roles_cfg.distinct_pairs:
        if author not in roles_cfg.roles or verifier not in roles_cfg.roles:
            report.errors.append(f"Unabhängigkeits-Paar unbekannt: {author} vs {verifier}")
            continue
        a_cfg = roles_cfg.roles[author]
        v_cfg = roles_cfg.roles[verifier]
        if a_cfg.model == v_cfg.model or a_cfg.family == v_cfg.family:
            report.errors.append(
                f"Modell-Unabhängigkeit verletzt: {author} ({a_cfg.family}/{a_cfg.model}) "
                f"und {verifier} ({v_cfg.family}/{v_cfg.model}) teilen Modell/Familie"
            )


def validate_specs(repo_root: Path, report: ValidationReport) -> None:
    specs_dir = repo_root / "specs"
    budgets = load_budgets_config(repo_root)

    hlr_path = specs_dir / "hlr.yaml"
    req_path = specs_dir / "requirements.yaml"
    glossary_path = specs_dir / "glossary.yaml"
    spec_md_path = specs_dir / "spec.md"

    for required in (hlr_path, req_path, glossary_path, spec_md_path):
        if not required.is_file():
            report.errors.append(f"Spec-Pflichtdatei fehlt: {required}")
            return
        report.checked_files += 1

    try:
        hlr_file = HlrFile.model_validate(yaml.safe_load(hlr_path.read_text(encoding="utf-8")))
        req_file = RequirementsFile.model_validate(
            yaml.safe_load(req_path.read_text(encoding="utf-8"))
        )
        glossary = GlossaryFile.model_validate(
            yaml.safe_load(glossary_path.read_text(encoding="utf-8"))
        )
    except Exception as exc:
        report.errors.append(f"Spec-YAML-Schema ungültig: {exc}")
        return

    hlr_ids = {item.id for item in hlr_file.hlr}
    req_ids: set[str] = set()
    covered_hlrs: set[str] = set()

    for req in req_file.requirements:
        if req.id in req_ids:
            report.errors.append(f"Doppelte Anforderungs-ID: {req.id}")
        req_ids.add(req.id)
        if req.parent_id not in hlr_ids:
            report.errors.append(
                f"{req.id}: parent_id '{req.parent_id}' existiert nicht in specs/hlr.yaml"
            )
        else:
            covered_hlrs.add(req.parent_id)

    if req_file.requirements:
        uncovered = sorted(hlr_ids - covered_hlrs)
        for missing in uncovered:
            report.errors.append(
                f"{missing} hat keine abgeleitete Anforderung in requirements.yaml"
            )

        spec_text = spec_md_path.read_text(encoding="utf-8")
        for req_id in sorted(req_ids):
            if req_id not in spec_text:
                report.errors.append(f"{req_id} wird in specs/spec.md nicht referenziert")

    # Glossar: verbotene Aliase in specs/ aufspüren
    forbidden = [
        (term.term, alias)
        for term in glossary.terms
        for alias in term.forbidden_aliases
        if alias.strip()
    ]
    if forbidden:
        scan_files = [hlr_path, req_path, spec_md_path, *sorted((specs_dir / "adr").glob("*.md"))]
        for scan_file in scan_files:
            if not scan_file.is_file() or scan_file.name == "README.md":
                continue
            content = scan_file.read_text(encoding="utf-8")
            for canonical, alias in forbidden:
                pattern = re.compile(rf"\b{re.escape(alias)}\b", re.IGNORECASE)
                if pattern.search(content):
                    report.errors.append(
                        f"Verbotener Glossar-Alias '{alias}' in {scan_file.name} "
                        f"(nutze '{canonical}')"
                    )

    # ADRs prüfen
    adr_dir = specs_dir / "adr"
    for adr_file in sorted(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md")):
        _check_line_limit(adr_file, budgets.line_limits.adr_md, report)
        try:
            fm, _ = parse_yaml_frontmatter(adr_file)
            AdrFrontmatter.model_validate(fm)
        except Exception as exc:
            report.errors.append(f"ADR ungültig ({adr_file.name}): {exc}")

    # Baseline-Lock prüfen (falls eingefroren)
    lock_path = specs_dir / "baseline.lock.json"
    if lock_path.is_file():
        report.checked_files += 1
        try:
            lock = BaselineLock.model_validate(json.loads(lock_path.read_text(encoding="utf-8")))
        except Exception as exc:
            report.errors.append(f"baseline.lock.json ungültig: {exc}")
            return
        for rel_path, expected_hash in lock.files.items():
            target = repo_root / rel_path
            if not target.is_file():
                report.errors.append(f"Gesperrte Baseline-Datei fehlt: {rel_path}")
            elif sha256_file(target) != expected_hash:
                report.errors.append(
                    f"Gesperrte Baseline-Datei verändert: {rel_path} (SHA256-Abweichung)"
                )


def validate_registries(repo_root: Path, report: ValidationReport) -> None:
    ec_path = repo_root / "factory/registry/error-classes.yaml"
    exp_path = repo_root / "factory/registry/experiments.yaml"
    for path, model_cls in (
        (ec_path, ErrorClassesRegistry),
        (exp_path, ExperimentsRegistry),
    ):
        if not path.is_file():
            report.errors.append(f"Registry fehlt: {path}")
            continue
        report.checked_files += 1
        try:
            model_cls.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        except Exception as exc:
            report.errors.append(f"Registry ungültig ({path.name}): {exc}")


def validate_repo(repo_root: Path) -> ValidationReport:
    report = ValidationReport()
    validate_agents_and_budgets(repo_root, report)
    validate_specs(repo_root, report)
    validate_registries(repo_root, report)
    return report


def is_path_allowed_for_role(rel_path: str, allowed_rw: list[str]) -> bool:
    norm = Path(rel_path).as_posix().lstrip("./")
    for prefix in allowed_rw:
        clean = Path(prefix).as_posix().strip("/")
        if norm == clean or norm.startswith(f"{clean}/"):
            return True
    return False


def validate_changed_paths(
    repo_root: Path,
    role: str,
    changed_files: list[str],
) -> list[str]:
    """Prüft, ob eine Rolle nur ihre erlaubten Schreibpfade verändert hat."""
    if role == "human":
        return []
    cards = load_role_cards(repo_root)
    if role not in cards:
        return [f"Unbekannte Rolle: {role}"]
    allowed_rw = cards[role].mount_rw
    violations: list[str] = []
    for rel in changed_files:
        if not is_path_allowed_for_role(rel, allowed_rw):
            violations.append(
                f"Pfadschutz verletzt: Rolle '{role}' darf '{rel}' nicht ändern "
                f"(erlaubt: {allowed_rw or 'keine'})"
            )
    return violations


def validate_git_diff(repo_root: Path, role: str, base: str, head: str) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "diff", "--name-only", f"{base}..{head}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return [f"git diff fehlgeschlagen: {proc.stderr.strip()}"]
    changed = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    return validate_changed_paths(repo_root, role, changed)
