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
        text = sys.stdin.buffer.read().decode("utf-8")
    resulting_slug = to_slug(text)
    sys.stdout.write(f"{resulting_slug}\n")
    return 0
