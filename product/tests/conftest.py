"""Pytest configuration for product unit tests."""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"


def pytest_configure(config) -> None:
    if str(_SRC) not in sys.path:
        sys.path.insert(0, str(_SRC))
    config.addinivalue_line(
        "markers",
        "req(*req_ids): link test to requirement IDs in specs/requirements.yaml.",
    )
