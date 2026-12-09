"""Ticket tests for Issue #1 (REQ-0001, REQ-0002) and Issue #2 (REQ-0003, REQ-0004, REQ-0005)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from slugify import to_slug

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "product" / "src"


def run_cli(*args: str | bytes, stdin: bytes = b"", lc_all: str | None = None):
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


def assert_usage_error(result: subprocess.CompletedProcess[bytes]) -> None:
    assert result.returncode == 2
    assert result.stdout == b""
    assert result.stderr != b""


@pytest.mark.req("REQ-0001")
def test_req_0001_cli_positional_criterion():
    result = run_cli("Don't Panic! 42")
    assert result.returncode == 0
    assert result.stdout == b"don-t-panic-42\n"
    assert result.stderr == b""


@pytest.mark.req("REQ-0001")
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


@pytest.mark.req("REQ-0001")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("café", "caf"),
        ("Straße", "stra-e"),
        ("日本語 abc", "abc"),
        ("a\U0001f600b", "a-b"),
        # Non-ASCII case-folding chars must remain separators.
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


@pytest.mark.req("REQ-0002")
def test_req_0002_cli_stdin_criterion():
    result = run_cli(stdin=b"Hello\nWorld")
    assert result.returncode == 0
    assert result.stdout == b"hello-world\n"
    assert result.stderr == b""


@pytest.mark.req("REQ-0002")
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


@pytest.mark.req("REQ-0002")
def test_req_0002_cli_positional_precedence():
    result = run_cli("Positional Arg", stdin=b"Hello\nWorld\n")
    assert result.returncode == 0
    assert result.stdout == b"positional-arg\n"
    assert result.stderr == b""


@pytest.mark.req("REQ-0003")
def test_req_0003_cli_max_len_criteria():
    space_result = run_cli("hello-world", "--max-len", "6")
    assert space_result.returncode == 0
    assert space_result.stdout == b"hello\n"
    assert space_result.stderr == b""

    equals_result = run_cli("hello-world", "--max-len=8")
    assert equals_result.returncode == 0
    assert equals_result.stdout == b"hello-wo\n"
    assert equals_result.stderr == b""


@pytest.mark.req("REQ-0003")
@pytest.mark.parametrize(
    ("text", "limit", "expected"),
    [
        ("hello-world", 1, "h"),
        ("hello-world", 6, "hello"),
        ("hello-world", 8, "hello-wo"),
        ("hello-world", 11, "hello-world"),
        ("hello-world", 50, "hello-world"),
        ("ab cd", 3, "ab"),
        ("a b c d", 2, "a"),
        ("a---b", 2, "a"),
        ("caf\u00e9 bar", 5, "caf-b"),
    ],
)
def test_req_0003_max_len_truncation_and_trailing_hyphen(
    text: str, limit: int, expected: str
):
    assert to_slug(text, max_len=limit) == expected

    for args in (
        [text, "--max-len", str(limit)],
        [text, f"--max-len={limit}"],
        ["--max-len", str(limit), text],
        [f"--max-len={limit}", text],
    ):
        result = run_cli(*args)
        assert result.returncode == 0
        assert result.stdout == f"{expected}\n".encode("ascii")
        assert result.stderr == b""

    stdin_result = run_cli("--max-len", str(limit), stdin=text.encode("utf-8"))
    assert stdin_result.returncode == 0
    assert stdin_result.stdout == f"{expected}\n".encode("ascii")
    assert stdin_result.stderr == b""


@pytest.mark.req("REQ-0003")
@pytest.mark.parametrize("bad_max_len", [0, -1, True])
def test_req_0003_to_slug_rejects_invalid_max_len(bad_max_len: int):
    with pytest.raises(ValueError):
        to_slug("hello-world", max_len=bad_max_len)


@pytest.mark.req("REQ-0004")
@pytest.mark.parametrize(
    ("args", "stdin_data"),
    [
        (["-h"], b""),
        (["--help"], b""),
        (["-h", "hello"], b""),
        (["--help", "hello"], b""),
        (["-h"], b"hello"),
        (["--help"], b"hello"),
        (["--unknown"], b""),
        (["--foo=bar"], b""),
        (["-x"], b""),
        (["hello-world", "--max", "5"], b""),
        (["hello-world", "--max=5"], b""),
        (["hello-world", "--max-l", "5"], b""),
        (["hello-world", "--max-le=5"], b""),
        (["hello-world", "--m", "5"], b""),
        (["hello-world", "--he"], b""),
        (["hello-world", "--hel"], b""),
    ],
)
def test_req_0004_cli_unknown_flags_and_abbreviations(
    args: list[str], stdin_data: bytes
):
    assert_usage_error(run_cli(*args, stdin=stdin_data))


@pytest.mark.req("REQ-0004")
@pytest.mark.parametrize(
    ("args", "stdin_data"),
    [
        (["one", "two"], b""),
        (["--max-len", "3", "a", "b"], b""),
        (["a", "b", "--max-len", "3"], b""),
        (["one", "two"], b"three"),
    ],
)
def test_req_0004_cli_extra_positional_args(args: list[str], stdin_data: bytes):
    assert_usage_error(run_cli(*args, stdin=stdin_data))


@pytest.mark.req("REQ-0004")
@pytest.mark.parametrize(
    ("args", "stdin_data"),
    [
        (["--max-len"], b""),
        (["hello", "--max-len"], b""),
        (["--max-len", "0"], b"hello world"),
        (["--max-len=abc"], b"hello world"),
    ],
)
def test_req_0004_cli_missing_or_stdin_bad_max_len(args: list[str], stdin_data: bytes):
    assert_usage_error(run_cli(*args, stdin=stdin_data))


@pytest.mark.req("REQ-0004")
@pytest.mark.parametrize(
    "bad_value",
    [
        "0",
        "00",
        "-1",
        "-0",
        "+3",
        "abc",
        "1.5",
        "1e2",
        "0x10",
        "1_000",
        " 3",
        "3 ",
        "\u0663",
        "\uff13",
        "",
        "9" * 5000,
    ],
)
def test_req_0004_cli_invalid_max_len_values(bad_value: str):
    assert_usage_error(run_cli("hello-world", "--max-len", bad_value))
    assert_usage_error(run_cli("hello-world", f"--max-len={bad_value}"))


@pytest.mark.req("REQ-0004")
@pytest.mark.parametrize(
    ("args", "stdin_data", "lc_all"),
    [
        ([], b"\xff", None),
        ([], b"hello \xff world", None),
        ([], b"hello\xc3", None),
        ([], b"\xc0\xaf", None),
        ([], b"\xed\xa0\x80", None),
        (["--max-len", "5"], b"hello \xff world", None),
        ([b"\xff"], b"", None),
        ([b"hello \xff world"], b"", None),
        ([b"caf\xe9"], b"", None),
        ([b"\xc0\xaf"], b"", None),
        ([b"\xed\xa0\x80"], b"", None),
        ([b"bad \xff arg"], b"good text", None),
        ([b"caf\xe9"], b"", "C"),
    ],
)
def test_req_0004_cli_invalid_utf8_stdin_and_argv(
    args: list[str | bytes], stdin_data: bytes, lc_all: str | None
):
    assert_usage_error(run_cli(*args, stdin=stdin_data, lc_all=lc_all))


@pytest.mark.req("REQ-0005")
@pytest.mark.parametrize(
    ("args", "stdin_data"),
    [
        ([""], b""),
        (["   "], b""),
        (["\t\n"], b""),
        (["!!!"], b""),
        (["---"], b""),
        (["\u65e5\u672c\u8a9e"], b""),
        (["\u00e9\u00e9\u00e9"], b""),
        (["\U0001f600"], b""),
        ([], b""),
        ([], b"   \n"),
        ([], b"!!!"),
        ([], "\u65e5\u672c\u8a9e".encode("utf-8")),
        (["", "--max-len", "5"], b""),
        (["!!!", "--max-len", "1"], b""),
        (["   ", "--max-len", "3"], b""),
        (["\u65e5\u672c\u8a9e", "--max-len", "4"], b""),
        ([""], b"hello"),
    ],
)
def test_req_0005_cli_empty_resulting_slug(args: list[str], stdin_data: bytes):
    assert_usage_error(run_cli(*args, stdin=stdin_data))
