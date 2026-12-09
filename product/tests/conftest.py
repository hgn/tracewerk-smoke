"""Pytest configuration for product unit tests."""


def pytest_configure(config) -> None:
    config.addinivalue_line(
        "markers",
        "req(*req_ids): link test to requirement IDs in specs/requirements.yaml.",
    )
