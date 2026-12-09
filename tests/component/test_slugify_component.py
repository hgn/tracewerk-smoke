"""Black-box component tests for the slugify CLI.

Every test runs `PYTHONPATH=product/src python3 -m slugify` in a subprocess and
checks only stdout, stderr, and the exit code. Each test names its requirement
IDs with the `req` decorator.
"""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def req(*req_ids):
    def decorate(func):
        func.req_ids = req_ids
        return func

    return decorate


def run(*args, stdin=b""):
    env = dict(os.environ, PYTHONPATH="product/src")
    return subprocess.run(
        ["python3", "-m", "slugify", *args],
        input=stdin,
        capture_output=True,
        cwd=ROOT,
        env=env,
        timeout=30,
        check=False,
    )


def utf8(text):
    return text.encode("utf-8")


def assert_slug(result, expected):
    assert result.returncode == 0, result.stderr
    assert result.stdout == utf8(expected + "\n")
    assert result.stderr == b""


def assert_usage_error(result):
    assert result.returncode == 2
    assert result.stdout == b""
    assert result.stderr != b""


# REQ-0001: positional text to slug


@req("REQ-0001")
def test_req_0001_criterion_example():
    assert_slug(run("Don't Panic! 42"), "don-t-panic-42")


@req("REQ-0001")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("hello", "hello"),
        ("Hello World", "hello-world"),
        ("HELLO", "hello"),
        ("MiXeD CaSe 123", "mixed-case-123"),
        ("abcdefghijklmnopqrstuvwxyz0123456789", "abcdefghijklmnopqrstuvwxyz0123456789"),
        ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"),
        ("a", "a"),
        ("7", "7"),
    ],
)
def test_req_0001_lowercases_ascii_and_joins_words(text, expected):
    assert_slug(run(text), expected)


@req("REQ-0001")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("  hello   world  ", "hello-world"),
        ("hello---world", "hello-world"),
        ("x--hello--", "x-hello"),
        ("a_b.c,d/e\\f:g;h", "a-b-c-d-e-f-g-h"),
        ("a\tb\nc\rd", "a-b-c-d"),
        ("!!!hello???", "hello"),
        ("x@y#z$1%2^3&4*5", "x-y-z-1-2-3-4-5"),
        ("a b", "a-b"),
        ("under_score", "under-score"),
    ],
)
def test_req_0001_separator_runs_collapse_to_single_hyphen(text, expected):
    assert_slug(run(text), expected)


@req("REQ-0001")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("café", "caf"),
        ("cafés", "caf-s"),
        ("Straße", "stra-e"),
        ("ÀB", "b"),
        ("naïve idea", "na-ve-idea"),
        ("日本語 abc", "abc"),
        ("a☃b", "a-b"),
        ("a\U0001f600b", "a-b"),
        ("aKb", "a-b"),
        ("aſb", "a-b"),
        ("aİb", "a-b"),
        ("a٣b", "a-b"),
        ("a b", "a-b"),
    ],
)
def test_req_0001_non_ascii_characters_are_separators(text, expected):
    assert_slug(run(text), expected)


@req("REQ-0001")
def test_req_0001_digits_only_input():
    assert_slug(run("2026 12 09"), "2026-12-09")


@req("REQ-0001")
def test_req_0001_long_input():
    words = [f"Word{i}" for i in range(500)]
    expected = "-".join(word.lower() for word in words)
    assert_slug(run(" ".join(words)), expected)


@req("REQ-0001")
def test_req_0001_output_is_deterministic():
    results = [run("Don't Panic! 42") for _ in range(3)]
    assert len({(r.stdout, r.stderr, r.returncode) for r in results}) == 1
    assert results[0].stdout == b"don-t-panic-42\n"


# REQ-0002: stdin fallback and positional precedence


@req("REQ-0002")
def test_req_0002_criterion_stdin_example():
    assert_slug(run(stdin=b"Hello\nWorld"), "hello-world")


@req("REQ-0002")
@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ("Hello World", "hello-world"),
        ("Hello World\n", "hello-world"),
        ("Hello\r\nWorld\r\n", "hello-world"),
        ("  spaced   out  \n\n", "spaced-out"),
        ("Don't Panic! 42", "don-t-panic-42"),
        ("line one\nline two\nline three\n", "line-one-line-two-line-three"),
        ("x", "x"),
    ],
)
def test_req_0002_stdin_is_converted(data, expected):
    assert_slug(run(stdin=utf8(data)), expected)


@req("REQ-0002")
@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ("café", "caf"),
        ("Straße nord", "stra-e-nord"),
        ("日本語 abc", "abc"),
        ("a\U0001f600b", "a-b"),
        ("aKb", "a-b"),
    ],
)
def test_req_0002_stdin_non_ascii_is_separator(data, expected):
    assert_slug(run(stdin=utf8(data)), expected)


@req("REQ-0002")
def test_req_0002_positional_wins_over_stdin():
    assert_slug(run("from arg", stdin=b"from stdin"), "from-arg")


@req("REQ-0002")
def test_req_0002_positional_wins_over_multiline_stdin():
    assert_slug(run("Positional", stdin=b"Hello\nWorld\n"), "positional")


@req("REQ-0002")
def test_req_0002_stdin_with_max_len():
    assert_slug(run("--max-len", "6", stdin=b"hello world\n"), "hello")


@req("REQ-0002")
def test_req_0002_stdin_output_is_deterministic():
    results = [run(stdin=b"Hello\nWorld") for _ in range(3)]
    assert len({(r.stdout, r.stderr, r.returncode) for r in results}) == 1
    assert results[0].stdout == b"hello-world\n"


@req("REQ-0002")
def test_req_0002_stdin_has_no_effect_on_positional_result():
    without = run("Same Text")
    with_stdin = run("Same Text", stdin=b"other input")
    assert without.stdout == with_stdin.stdout == b"same-text\n"
    assert without.returncode == with_stdin.returncode == 0


# REQ-0003: --max-len truncation


@req("REQ-0003")
def test_req_0003_criterion_space_separated():
    assert_slug(run("hello-world", "--max-len", "6"), "hello")


@req("REQ-0003")
def test_req_0003_criterion_equals_form():
    assert_slug(run("hello-world", "--max-len=8"), "hello-wo")


@req("REQ-0003")
@pytest.mark.parametrize(
    ("limit", "expected"),
    [
        (1, "h"),
        (2, "he"),
        (5, "hello"),
        (6, "hello"),
        (7, "hello-w"),
        (10, "hello-worl"),
        (11, "hello-world"),
        (12, "hello-world"),
        (1000, "hello-world"),
    ],
)
@pytest.mark.parametrize("form", ["space", "equals"])
def test_req_0003_cuts_to_at_most_n_chars(form, limit, expected):
    args = ["--max-len", str(limit)] if form == "space" else [f"--max-len={limit}"]
    assert_slug(run("hello-world", *args), expected)


@req("REQ-0003")
def test_req_0003_flag_before_positional():
    assert_slug(run("--max-len", "6", "hello world"), "hello")
    assert_slug(run("--max-len=8", "hello world"), "hello-wo")


@req("REQ-0003")
def test_req_0003_flag_after_positional():
    assert_slug(run("hello world", "--max-len", "6"), "hello")
    assert_slug(run("hello world", "--max-len=8"), "hello-wo")


@req("REQ-0003")
def test_req_0003_applies_after_conversion():
    assert_slug(run("Hello,   World!", "--max-len", "8"), "hello-wo")


@req("REQ-0003")
@pytest.mark.parametrize(
    ("text", "limit", "expected"),
    [
        ("ab cd", 3, "ab"),
        ("ab cd", 2, "ab"),
        ("ab cd", 4, "ab-c"),
        ("a b c d", 2, "a"),
        ("a b c d", 3, "a-b"),
        ("a b c d", 4, "a-b"),
        ("a---b", 2, "a"),
        ("abc   def", 4, "abc"),
    ],
)
def test_req_0003_strips_trailing_hyphen_after_cut(text, limit, expected):
    assert_slug(run(text, "--max-len", str(limit)), expected)


@req("REQ-0003")
def test_req_0003_default_is_unlimited():
    text = "-".join(["segment"] * 200)
    assert_slug(run(text), text)
    assert_slug(run(text, "--max-len", "100000"), text)


@req("REQ-0003")
def test_req_0003_exact_length_keeps_whole_slug():
    assert_slug(run("hello-world", "--max-len", "11"), "hello-world")


@req("REQ-0003")
def test_req_0003_minimum_value_one():
    assert_slug(run("Zebra", "--max-len", "1"), "z")


@req("REQ-0003")
def test_req_0003_non_ascii_does_not_count_toward_length():
    assert_slug(run("café bar", "--max-len", "5"), "caf-b")


@req("REQ-0003")
def test_req_0003_output_is_deterministic():
    results = [run("hello-world", "--max-len", "6") for _ in range(3)]
    assert len({(r.stdout, r.stderr, r.returncode) for r in results}) == 1
    assert results[0].stdout == b"hello\n"


# REQ-0004: exit 2 on invalid usage


@req("REQ-0004")
@pytest.mark.parametrize(
    "flag",
    ["-h", "--help", "--unknown", "--foo=bar", "-x", "-m", "--version", "-v"],
)
def test_req_0004_unknown_flags(flag):
    assert_usage_error(run(flag))


@req("REQ-0004")
@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_req_0004_help_flags_with_text_and_stdin(flag):
    assert_usage_error(run(flag, "hello"))
    assert_usage_error(run(flag, stdin=b"hello"))


@req("REQ-0004")
@pytest.mark.parametrize(
    "args",
    [
        ["--max", "5"],
        ["--max=5"],
        ["--max-l", "5"],
        ["--max-le", "5"],
        ["--max-le=5"],
        ["--m", "5"],
        ["--m=5"],
        ["--he"],
        ["--hel"],
    ],
)
def test_req_0004_prefix_abbreviations_are_rejected(args):
    assert_usage_error(run("hello-world", *args))


@req("REQ-0004")
@pytest.mark.parametrize(
    "args",
    [
        ["one", "two"],
        ["one", "two", "three"],
        ["hello", "world"],
        ["a", "b", "--max-len", "3"],
        ["--max-len", "3", "a", "b"],
        ["--max-len=3", "a", "b"],
    ],
)
def test_req_0004_extra_positional_arguments(args):
    assert_usage_error(run(*args))


@req("REQ-0004")
def test_req_0004_extra_positional_with_stdin():
    assert_usage_error(run("one", "two", stdin=b"three"))


@req("REQ-0004")
@pytest.mark.parametrize(
    "value",
    [
        "0",
        "00",
        "-1",
        "-0",
        "abc",
        "1.5",
        "1e2",
        "0x10",
        "+3",
        " 3",
        "3 ",
        "3a",
        "a3",
        "1,000",
        "٣",
        "３",
        "",
    ],
)
def test_req_0004_bad_max_len_value_space_form(value):
    assert_usage_error(run("hello-world", "--max-len", value))


@req("REQ-0004")
@pytest.mark.parametrize(
    "value",
    ["0", "00", "-1", "abc", "1.5", "+3", " 3", "3 ", "3a", "٣", "３", ""],
)
def test_req_0004_bad_max_len_value_equals_form(value):
    assert_usage_error(run("hello-world", f"--max-len={value}"))


@req("REQ-0004")
def test_req_0004_max_len_without_value():
    assert_usage_error(run("--max-len"))
    assert_usage_error(run("hello", "--max-len"))


@req("REQ-0004")
def test_req_0004_bad_max_len_with_stdin():
    assert_usage_error(run("--max-len", "0", stdin=b"hello world"))
    assert_usage_error(run("--max-len=abc", stdin=b"hello world"))


@req("REQ-0004")
@pytest.mark.parametrize(
    "data",
    [
        b"\xff",
        b"\xff\xfe",
        b"hello \xff world",
        b"hello\xc3",
        b"\xc0\xaf",
        b"\xed\xa0\x80",
        b"\x80abc",
        b"valid text\n\xf0\x28\x8c\x28",
    ],
)
def test_req_0004_invalid_utf8_stdin(data):
    assert_usage_error(run(stdin=data))


@req("REQ-0004")
def test_req_0004_invalid_utf8_stdin_with_max_len():
    assert_usage_error(run("--max-len", "5", stdin=b"hello \xff world"))


@req("REQ-0004")
@pytest.mark.parametrize(
    "arg",
    [
        b"\xff",
        b"hello \xff world",
        b"caf\xe9",
        b"hello\xc3",
        b"\xc0\xaf",
        b"\xed\xa0\x80",
    ],
)
def test_req_0004_invalid_utf8_argv(arg):
    assert_usage_error(run(arg))


@req("REQ-0004")
def test_req_0004_invalid_utf8_argv_with_stdin():
    assert_usage_error(run(b"bad \xff arg", stdin=b"good text"))


@req("REQ-0004")
def test_req_0004_error_output_is_deterministic():
    results = [run("--unknown") for _ in range(3)]
    assert all(r.returncode == 2 and r.stdout == b"" and r.stderr for r in results)
    assert len({(r.stdout, r.stderr, r.returncode) for r in results}) == 1


@req("REQ-0004")
def test_req_0004_error_leaves_no_partial_stdout():
    result = run("hello world", "--max-len", "0")
    assert result.stdout == b""
    assert result.returncode == 2
    assert result.stderr != b""


@req("REQ-0001", "REQ-0004")
def test_req_0004_valid_call_after_error_still_succeeds():
    assert_usage_error(run("--unknown"))
    assert_slug(run("Hello World"), "hello-world")
