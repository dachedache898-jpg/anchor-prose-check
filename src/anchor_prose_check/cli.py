"""Command-line entry point for anchor-prose-check."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .checker import check_pair


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="anchor-prose-check",
        description="Deterministic bilingual (EN/RO) anchor-preserving prose verifier.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_check = sub.add_parser("check", help="Verify edited text against original text")
    p_check.add_argument("original", type=Path, help="Path to original text file")
    p_check.add_argument("edited", type=Path, help="Path to edited text file")
    p_check.add_argument(
        "--allow-translation",
        action="store_true",
        help="Allow language switch between original and edited text",
    )
    p_check.add_argument(
        "--mode",
        choices=["balanced", "minimal", "conversational"],
        default="balanced",
        help="Requested editing mode",
    )

    args = parser.parse_args(argv)
    original = args.original.read_text(encoding="utf-8")
    edited = args.edited.read_text(encoding="utf-8")
    errors, warnings = check_pair(
        original,
        edited,
        allow_translation=args.allow_translation,
        mode=args.mode,
    )

    print(f"ANCHOR-PROSE-CHECK: {len(errors)} error(s) | {len(warnings)} warning(s)")
    for err in errors:
        print(f"  ERROR: {err}")
    for warn in warnings:
        print(f"  WARN:  {warn}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
