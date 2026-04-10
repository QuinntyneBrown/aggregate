"""Code aggregation service.

Reads discovered files and writes them into a single output file with
clear delimiters. Optionally applies comment stripping and whitespace
stripping to each file's content.
"""

from __future__ import annotations

import dataclasses
import logging
import os
from typing import Optional

from aggregate.services.comment_stripper import CommentStripper
from aggregate.services.whitespace_stripper import WhitespaceStripper


@dataclasses.dataclass(frozen=True)
class AggregationResult:
    file_count: int
    total_lines: int
    output_size: int


class CodeAggregatorService:

    def __init__(
        self,
        comment_stripper: CommentStripper,
        whitespace_stripper: WhitespaceStripper,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self._comment_stripper = comment_stripper
        self._whitespace_stripper = whitespace_stripper
        self._logger = logger or logging.getLogger(__name__)

    def aggregate(
        self,
        files: list[str],
        repository_path: str,
        output_path: str,
        strip_comments: bool,
        strip_whitespace: bool,
    ) -> AggregationResult:
        total_lines = 0

        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as writer:
            for i, file_path in enumerate(files):
                rel_path = os.path.relpath(file_path, repository_path).replace(
                    "\\", "/"
                )

                content = open(file_path, "r", encoding="utf-8").read()

                if strip_comments:
                    ext = os.path.splitext(file_path)[1]
                    content = self._comment_stripper.strip_comments(content, ext)

                if strip_whitespace:
                    content = self._whitespace_stripper.strip_whitespace(content)

                total_lines += self._count_lines(content)

                if i > 0:
                    writer.write("\n")

                writer.write(f"=== FILE: {rel_path} ===\n")
                writer.write(content)
                if content and not content.endswith("\n"):
                    writer.write("\n")
                writer.write(f"=== END FILE: {rel_path} ===\n")

        output_size = os.path.getsize(output_path)

        self._logger.info("Total files processed: %d", len(files))
        self._logger.info("Total lines of code: %d", total_lines)
        self._logger.info("Output file size: %s", self.format_file_size(output_size))

        return AggregationResult(
            file_count=len(files),
            total_lines=total_lines,
            output_size=output_size,
        )

    @staticmethod
    def _count_lines(content: str) -> int:
        if not content:
            return 0
        lines = 1
        for ch in content:
            if ch == "\n":
                lines += 1
        return lines

    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        if size_bytes < 1024:
            return f"{size_bytes} bytes"
        if size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        return f"{size_bytes / (1024 * 1024):.1f} MB"
