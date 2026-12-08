"""Laden und Parsen der Fabrik-Konfiguration und Rollenkarten."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

import yaml

from factory.models import (
    BudgetsConfig,
    RatchetBaseline,
    RoleCard,
    RoleModelConfig,
    RolesConfig,
)


def find_repo_root(start: Path | None = None) -> Path:
    """Findet das Repository-Root anhand von AGENTS.md und factory/."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / "factory").is_dir():
            return candidate
    msg = f"Kein Tracewerk-Repo-Root ab {current} gefunden."
    raise FileNotFoundError(msg)


def parse_yaml_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    """Extrahiert YAML-Frontmatter und Body aus einer Markdown-Datei."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        msg = f"{path}: Fehlendes YAML-Frontmatter ('---')."
        raise ValueError(msg)
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            raw_yaml = "\n".join(lines[1:idx])
            body = "\n".join(lines[idx + 1 :])
            data = yaml.safe_load(raw_yaml) or {}
            if not isinstance(data, dict):
                msg = f"{path}: Frontmatter muss ein YAML-Mapping sein."
                raise ValueError(msg)
            return data, body
    msg = f"{path}: Nicht geschlossenes YAML-Frontmatter."
    raise ValueError(msg)


def load_roles_config(repo_root: Path) -> RolesConfig:
    raw = tomllib.loads((repo_root / "factory/config/roles.toml").read_text(encoding="utf-8"))
    pairs_raw = raw.get("independence", {}).get("distinct_pairs", [])
    pairs: list[tuple[str, str]] = [(str(a), str(b)) for a, b in pairs_raw]
    roles_raw = raw.get("roles", {})
    roles = {name: RoleModelConfig.model_validate(cfg) for name, cfg in roles_raw.items()}
    return RolesConfig(distinct_pairs=pairs, roles=roles)


def load_budgets_config(repo_root: Path) -> BudgetsConfig:
    raw = tomllib.loads((repo_root / "factory/config/budgets.toml").read_text(encoding="utf-8"))
    return BudgetsConfig.model_validate(raw)


def load_ratchet_baseline(repo_root: Path) -> RatchetBaseline:
    raw = json.loads((repo_root / "factory/config/ratchet.json").read_text(encoding="utf-8"))
    return RatchetBaseline.model_validate(raw)


def save_ratchet_baseline(repo_root: Path, baseline: RatchetBaseline) -> None:
    path = repo_root / "factory/config/ratchet.json"
    path.write_text(
        json.dumps(baseline.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )


def load_role_cards(repo_root: Path) -> dict[str, RoleCard]:
    cards: dict[str, RoleCard] = {}
    roles_dir = repo_root / ".agents/roles"
    for md in sorted(roles_dir.glob("*.md")):
        frontmatter, _ = parse_yaml_frontmatter(md)
        card = RoleCard.model_validate(frontmatter)
        if card.role != md.stem:
            msg = f"{md}: role '{card.role}' passt nicht zum Dateinamen '{md.stem}'."
            raise ValueError(msg)
        cards[card.role] = card
    return cards
