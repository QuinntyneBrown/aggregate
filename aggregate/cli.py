"""CLI argument parsing and input validation."""

from __future__ import annotations

import argparse
import dataclasses
import logging
import os
import sys
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclasses.dataclass(frozen=True)
class AggregateCommand:
    path: str
    output: str
    strip_comments: bool
    strip_whitespace: bool
    ignore: list[str]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aggregate",
        description="Aggregate repository source files into a single output file for LLM consumption",
    )

    parser.add_argument(
        "--path",
        required=True,
        help="The root path of the repository to scan",
    )
    parser.add_argument(
        "--output",
        default="codebase.txt",
        help="The output file path for the aggregated content (default: codebase.txt)",
    )
    parser.add_argument(
        "--strip-comments",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Remove comments from source files (default: enabled)",
    )
    parser.add_argument(
        "--strip-whitespace",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Collapse unnecessary whitespace in source files (default: enabled)",
    )
    parser.add_argument(
        "--ignore",
        nargs="+",
        action="append",
        default=[],
        help="Additional folders/paths to exclude (can be specified multiple times)",
    )

    return parser


def validate_inputs(args: argparse.Namespace) -> AggregateCommand:
    # Resolve and validate --path
    repo_path = Path(args.path).resolve()

    if not repo_path.exists() or not repo_path.is_dir():
        logger.error("The specified path does not exist or is not a directory: %s", repo_path)
        sys.exit(1)

    if repo_path.is_symlink():
        logger.warning("Path is a symlink, resolved to: %s", repo_path)

    # Resolve --output
    output_path = Path(args.output).resolve()

    # Flatten ignore list (append + nargs="+" creates nested lists)
    ignore_flat: list[str] = []
    for group in args.ignore:
        ignore_flat.extend(group)

    return AggregateCommand(
        path=str(repo_path),
        output=str(output_path),
        strip_comments=args.strip_comments,
        strip_whitespace=args.strip_whitespace,
        ignore=ignore_flat,
    )
