"""Ticket tests for Issue #1 (REQ-0001, REQ-0002)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "product" / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from slugify import to_slug


def req(*req_ids: str):
    """Attach requirement IDs and pytest req marker to a test function."""

    def decorate(func):
        func.req_ids = req_ids
        return pytest.mark.req(*req_ids)(func)

    return decorate


def run_cli(*args: str, stdin: bytes = b"", lc_all: str | None = None):
    """Run the slugify CLI in a subprocess."""
    env = dict(os.environ, PYTHONPATH=str(SRC))
    if lc_all is not None:
        env["LC_ALL"] = lc_all
    return subprocess.run(
        [sys.executable, "-m", "slugify", *args],
        input=stdin,
        capture_output=True,
        cwd=ROOT,
        env=env,
        timeout=30,
        check=False,
    )


@req("REQ-0001")
def test_req_0001_cli_positional_criterion():
    result = run_cli("Don't Panic! 42")
    assert result.returncode == 0
    assert result.stdout == b"don-t-panic-42\n"
    assert result.stderr == b""


@req("REQ-0001")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello World", "hello-world"),
        (
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
            "abcdefghijklmnopqrstuvwxyz0123456789",
        ),
        ("  --leading---and---trailing--  ", "leading-and-trailing"),
        ("a_b.c,d/e:f;g!h?i", "a-b-c-d-e-f-g-h-i"),
        ("  42  ", "42"),
    ],
)
def test_req_0001_ascii_lowercasing_and_word_runs(text: str, expected: str):
    assert to_slug(text) == expected


@req("REQ-0001")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("café", "caf"),
        ("Straße", "stra-e"),
        ("日本語 abc", "abc"),
        ("a\U0001f600b", "a-b"),
        # Unicode characters whose case folding yields ASCII letters must remain separators.
        ("a\u212ab", "a-b"),
        ("a\u0130b", "a-b"),
        ("a\u017fb", "a-b"),
        # Non-ASCII digits must remain separators.
        ("a\u0663b", "a-b"),
    ],
)
def test_req_0001_non_ascii_separators(text: str, expected: str):
    assert to_slug(text) == expected
    result = run_cli(text)
    assert result.returncode == 0
    assert result.stdout == f"{expected}\n".encode("ascii")
    assert result.stderr == b""


@req("REQ-0002")
def test_req_0002_cli_stdin_criterion():
    result = run_cli(stdin=b"Hello\nWorld")
    assert result.returncode == 0
    assert result.stdout == b"hello-world\n"
    assert result.stderr == b""


@req("REQ-0002")
@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ("Hello\r\nWorld\r\n", "hello-world"),
        ("line one\nline two\n", "line-one-line-two"),
        ("café\nStraße\n", "caf-stra-e"),
        ("日本語 abc\na\U0001f600b", "abc-a-b"),
        ("a\u212ab\na\u0130b", "a-b-a-b"),
    ],
)
def test_req_0002_cli_stdin_utf8_and_multiline(data: str, expected: str):
    result = run_cli(stdin=data.encode("utf-8"), lc_all="C")
    assert result.returncode == 0
    assert result.stdout == f"{expected}\n".encode("ascii")
    assert result.stderr == b""


@req("REQ-0002")
def test_req_0002_cli_positional_precedence():
    result = run_cli("Positional Arg", stdin=b"Hello\nWorld\n")
    assert result.returncode == 0
    assert result.stdout == b"positional-arg\n"
    assert result.stderr == b""


@req("REQ-0002")
@pytest.mark.parametrize(
    "data",
    [
        b"\xff",
        b"hello \xff world",
        b"hello\xc3",
    ],
)
def test_req_0002_cli_invalid_utf8_stdin_exits_cleanly(data: bytes):
    result = run_cli(stdin=data, lc_all="C")
    assert result.returncode == 2
    assert result.stdout == b""
    assert result.stderr != b""
    assert b"Traceback" not in result.stderr


@req("REQ-0001", "REQ-0002")
@pytest.mark.parametrize(
    ("args", "stdin"),
    [
        (("",), b""),
        (("   ",), b""),
        (("!!!",), b""),
        (("日本語",), b""),
        ((), b""),
        ((), b"!!!\n"),
        (("",), b"Hello\nWorld\n"),
    ],
)
def test_cli_empty_resulting_slug_exits_with_error(args: tuple[str, ...], stdin: bytes):
    result = run_cli(*args, stdin=stdin)
    assert result.returncode == 2
    assert result.stdout == b""
    assert result.stderr != b""
