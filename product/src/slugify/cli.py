"""Command-line entrypoint logic for slugify."""

import argparse
import sys

from slugify.core import to_slug


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="slugify",
        add_help=False,
        allow_abbrev=False,
    )
    parser.add_argument("text", nargs="?")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.text is not None:
        text = args.text
    else:
        try:
            text = sys.stdin.buffer.read().decode("utf-8")
        except UnicodeDecodeError as exc:
            sys.stderr.write(f"slugify: error: invalid UTF-8 stdin: {exc}\n")
            return 2
    resulting_slug = to_slug(text)
    if not resulting_slug:
        sys.stderr.write("slugify: error: resulting slug is empty\n")
        return 2
    sys.stdout.write(f"{resulting_slug}\n")
    return 0
