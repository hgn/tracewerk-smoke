import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = os.environ.get("SLUGIFY_SRC", str(ROOT / "product" / "src"))
TIMEOUT_SECONDS = 20


class Run:
    def __init__(self, label, code, out, err):
        self.label = label
        self.code = code
        self.out = out
        self.err = err


def run_cli(*args, stdin=b""):
    env = dict(os.environ)
    env["LC_ALL"] = "C.UTF-8"
    env["PYTHONPATH"] = os.pathsep.join(
        [SOURCE_DIR] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])
    )
    if isinstance(stdin, str):
        stdin = stdin.encode("utf-8")
    shown = " ".join(a if isinstance(a, str) else repr(a) for a in args)
    label = f"`slugify {shown}` with stdin {stdin[:40]!r}"
    try:
        done = subprocess.run(
            [sys.executable, "-m", "slugify", *args],
            check=False,
            input=stdin,
            capture_output=True,
            cwd=ROOT,
            env=env,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        fail(f"{label} did not finish within {TIMEOUT_SECONDS} seconds")
    return Run(label, done.returncode, done.stdout, done.stderr)


def fail(message):
    pytest.fail(" ".join(message.split()), pytrace=False)


def expect_slug(run, slug):
    if run.code != 0:
        fail(f"{run.label} exited {run.code} instead of 0, stderr {run.err[:60]!r}")
    if run.out != slug.encode("utf-8") + b"\n":
        fail(f"{run.label} printed {run.out[:80]!r} instead of {slug + chr(10)!r}")
    if run.err != b"":
        fail(f"{run.label} printed {run.err[:60]!r} on stderr instead of nothing")


def expect_rejection(run):
    if run.code != 2:
        fail(f"{run.label} exited {run.code} instead of 2")
    if run.out != b"":
        fail(f"{run.label} printed {run.out[:60]!r} on stdout instead of nothing")
    if not run.err.strip():
        fail(f"{run.label} printed no message on stderr")


def test_hlr_positional_text_becomes_slug():
    expect_slug(run_cli("Hello World"), "hello-world")
    expect_slug(run_cli("ALREADY UPPER CASE"), "already-upper-case")


def test_hlr_success_writes_slug_and_newline_only():
    expect_slug(run_cli("A"), "a")


def test_hlr_digits_are_word_characters():
    expect_slug(run_cli("Route 66 N2"), "route-66-n2")
    expect_slug(run_cli("2024"), "2024")


def test_hlr_separator_runs_become_one_hyphen():
    expect_slug(run_cli("a  --__  b"), "a-b")
    expect_slug(run_cli("one,two;three"), "one-two-three")


def test_hlr_edge_separators_add_no_hyphen():
    expect_slug(run_cli("  --Edge Case!!  "), "edge-case")


def test_hlr_non_ascii_characters_act_as_separators():
    expect_slug(run_cli("Café Münster"), "caf-m-nster")
    expect_slug(run_cli("abc日本語def"), "abc-def")


def test_hlr_non_ascii_uppercase_is_not_case_folded():
    expect_slug(run_cli("ÀBC"), "bc")
    expect_slug(run_cli("aÉb"), "a-b")


def test_hlr_stdin_is_used_without_positional_argument():
    expect_slug(run_cli(stdin="Hello From Stdin"), "hello-from-stdin")


def test_hlr_stdin_trailing_newline_is_ignored():
    expect_slug(run_cli(stdin="Hello From Stdin\n"), "hello-from-stdin")


def test_hlr_stdin_is_decoded_as_utf8():
    expect_slug(run_cli(stdin="naïve café".encode()), "na-ve-caf")


def test_hlr_positional_wins_when_stdin_is_also_given():
    expect_slug(run_cli("From Argument", stdin="From Stdin"), "from-argument")


def test_hlr_max_len_cuts_slug_to_requested_length():
    expect_slug(run_cli("--max-len", "4", "abcdefghij"), "abcd")
    expect_slug(run_cli("--max-len=4", "abcdefghij"), "abcd")


def test_hlr_max_len_applies_to_stdin_input():
    expect_slug(run_cli("--max-len", "3", stdin="abcdef"), "abc")


def test_hlr_max_len_strips_trailing_hyphen_after_cut():
    expect_slug(run_cli("--max-len", "3", "ab-cd-ef"), "ab")
    expect_slug(run_cli("--max-len=6", "ab-cd-ef"), "ab-cd")


def test_hlr_max_len_of_one_keeps_first_character():
    expect_slug(run_cli("--max-len", "1", "xyz"), "x")


def test_hlr_max_len_above_length_keeps_slug():
    expect_slug(run_cli("--max-len", "11", "hello-world"), "hello-world")
    expect_slug(run_cli("--max-len=500", "hello-world"), "hello-world")


def test_hlr_without_max_len_length_is_unlimited():
    word = "a" * 300
    expect_slug(run_cli(f"{word} {word}"), f"{word}-{word}")


def test_hlr_unknown_flag_is_rejected():
    expect_rejection(run_cli("--bogus", "text"))
    expect_rejection(run_cli("-x", "text"))


def test_hlr_help_flags_are_rejected_as_unknown():
    expect_rejection(run_cli("-h"))
    expect_rejection(run_cli("--help"))


def test_hlr_extra_positional_argument_is_rejected():
    expect_rejection(run_cli("one", "two"))
    expect_rejection(run_cli("one", "two", "three"))


def test_hlr_invalid_utf8_stdin_is_rejected():
    expect_rejection(run_cli(stdin=b"valid \xff\xfe broken"))
    expect_rejection(run_cli(stdin=b"\xc3"))


def test_hlr_invalid_max_len_values_are_rejected():
    for value in ["0", "-1", "abc", "1.5", "+3", " 3", "", "٣"]:
        expect_rejection(run_cli(f"--max-len={value}", "hello"))
        expect_rejection(run_cli("--max-len", value, "hello"))


def test_hlr_non_ascii_only_input_is_rejected_as_empty():
    expect_rejection(run_cli("日本語"))
    expect_rejection(run_cli(stdin="日本語 ñ é"))


def test_req0005_empty_positional_text_is_rejected():
    expect_rejection(run_cli(""))


def test_req0005_spaces_only_text_is_rejected():
    expect_rejection(run_cli("   "))
    expect_rejection(run_cli("\t \t"))


def test_req0005_punctuation_only_text_is_rejected():
    expect_rejection(run_cli("!!!"))
    expect_rejection(run_cli("_-_.,;"))


def test_req0005_empty_stdin_is_rejected():
    expect_rejection(run_cli(stdin=b""))


def test_req0005_whitespace_only_stdin_is_rejected():
    expect_rejection(run_cli(stdin="  \n\n \t "))
    expect_rejection(run_cli(stdin="\n"))


def test_req0005_non_ascii_only_text_is_rejected():
    expect_rejection(run_cli("日本語 ñ"))
    expect_rejection(run_cli("é"))


def test_req0005_empty_slug_with_max_len_is_rejected():
    expect_rejection(run_cli("--max-len", "5", "!!!"))
    expect_rejection(run_cli("--max-len=5", ""))
