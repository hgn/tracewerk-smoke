"""Command-line entrypoint logic for slugify."""

import argparse
import os
import re
import sys

from slugify.core import to_slug

_MAX_LEN_RE = re.compile(r"[0-9]+", re.ASCII)


def parse_max_len(raw: str) -> int:
    """Parse --max-len as an integer >= 1 from ASCII digits only."""
    error = argparse.ArgumentTypeError(f"invalid --max-len value: {raw!a}")
    if _MAX_LEN_RE.fullmatch(raw) is None:
        raise error
    try:
        value = int(raw)
    except ValueError as exc:
        raise error from exc
    if value < 1:
        raise error
    return value


def build_parser() -> argparse.ArgumentParser:
    """Build the strict CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="slugify",
        add_help=False,
        allow_abbrev=False,
    )
    parser.add_argument("--max-len", type=parse_max_len, default=None)
    parser.add_argument("text", nargs="?")
    return parser


def _decode_argv(argv: list[str] | None) -> list[str]:
    """Validate and return CLI arguments as strict UTF-8 strings."""
    raw_argv = sys.argv[1:] if argv is None else argv
    decoded: list[str] = []
    for arg in raw_argv:
        # sys.argv uses surrogateescape for raw OS bytes; re-encode via fsencode.
        raw_bytes = os.fsencode(arg) if argv is None else arg.encode("utf-8")
        decoded.append(raw_bytes.decode("utf-8"))
    return decoded


def _usage_error(message: str) -> int:
    sys.stderr.write(f"slugify: error: {message}\n")
    return 2


def main(argv: list[str] | None = None) -> int:
    """Run the slugify CLI and return a process exit code."""
    try:
        validated_argv = _decode_argv(argv)
    except UnicodeError:
        return _usage_error("invalid UTF-8 in arguments")

    try:
        args = build_parser().parse_args(validated_argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) and exc.code != 0 else 2

    if args.text is not None:
        text = args.text
    else:
        try:
            text = sys.stdin.buffer.read().decode("utf-8")
        except UnicodeDecodeError:
            return _usage_error("invalid UTF-8 in stdin")

    resulting_slug = to_slug(text, max_len=args.max_len)
    if not resulting_slug:
        return _usage_error("empty resulting slug")

    sys.stdout.write(f"{resulting_slug}\n")
    return 0
