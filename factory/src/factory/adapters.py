from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from factory.models import AgentRunResult, RoleModelConfig


@dataclass(frozen=True)
class InvocationSpec:
    role: str
    model_cfg: RoleModelConfig
    prompt: str
    schema_path: Path | None = None


class AgentAdapter(Protocol):
    name: str

    def build_command(self, spec: InvocationSpec) -> list[str]: ...

    def parse_output(self, role: str, raw_stdout: str) -> AgentRunResult: ...


def _extract_json_payload(raw_stdout: str) -> dict[str, object]:
    text = raw_stdout.strip()
    if not text:
        msg = "Empty agent output."
        raise ValueError(msg)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            msg = f"No valid JSON in agent output: {text[:200]}"
            raise ValueError(msg) from None
        parsed = json.loads(text[start : end + 1])

    if isinstance(parsed, dict) and isinstance(parsed.get("result"), dict):
        return dict(parsed["result"])
    if isinstance(parsed, dict) and isinstance(parsed.get("result"), str):
        inner = json.loads(parsed["result"])
        if isinstance(inner, dict):
            return dict(inner)
    if not isinstance(parsed, dict):
        msg = "Agent output must be a JSON object."
        raise ValueError(msg)
    return dict(parsed)


class AgyAdapter:
    name = "agy"

    def build_command(self, spec: InvocationSpec) -> list[str]:
        cmd = [
            "agy",
            "--dangerously-skip-permissions",
            "--model",
            spec.model_cfg.model,
            "--effort",
            spec.model_cfg.effort,
            "--output-format",
            "json",
            "--print-timeout",
            f"{spec.model_cfg.timeout_seconds}s",
        ]
        if spec.schema_path is not None:
            cmd.extend(["--json-schema", str(spec.schema_path)])
        cmd.extend(["--print", spec.prompt])
        return cmd

    def parse_output(self, role: str, raw_stdout: str) -> AgentRunResult:
        data = _extract_json_payload(raw_stdout)
        data.setdefault("role", role)
        return AgentRunResult.model_validate(data)


class ClaudeAdapter:
    name = "claude"

    def build_command(self, spec: InvocationSpec) -> list[str]:
        cmd = [
            "claude",
            "-p",
            "--dangerously-skip-permissions",
            "--model",
            spec.model_cfg.model,
            "--effort",
            spec.model_cfg.effort,
            "--output-format",
            "json",
            "--no-session-persistence",
        ]
        if spec.schema_path is not None:
            cmd.extend(["--json-schema", str(spec.schema_path)])
        cmd.append(spec.prompt)
        return cmd

    def parse_output(self, role: str, raw_stdout: str) -> AgentRunResult:
        data = _extract_json_payload(raw_stdout)
        data.setdefault("role", role)
        return AgentRunResult.model_validate(data)


class CodexAdapter:
    name = "codex"

    def build_command(self, spec: InvocationSpec) -> list[str]:
        cmd = [
            "codex",
            "exec",
            "--skip-git-repo-check",
            "--ephemeral",
            "--model",
            spec.model_cfg.model,
            "-c",
            f"model_reasoning_effort={spec.model_cfg.effort}",
        ]
        if spec.schema_path is not None:
            cmd.extend(["--output-schema", str(spec.schema_path)])
        cmd.append(spec.prompt)
        return cmd

    def parse_output(self, role: str, raw_stdout: str) -> AgentRunResult:
        data = _extract_json_payload(raw_stdout)
        data.setdefault("role", role)
        return AgentRunResult.model_validate(data)


def get_adapter(adapter_name: str) -> AgentAdapter:
    adapters: dict[str, AgentAdapter] = {
        "agy": AgyAdapter(),
        "claude": ClaudeAdapter(),
        "codex": CodexAdapter(),
    }
    if adapter_name not in adapters:
        msg = f"Unknown agent adapter: {adapter_name}"
        raise ValueError(msg)
    return adapters[adapter_name]
