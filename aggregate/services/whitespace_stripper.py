"""Whitespace stripping service.

Trims trailing whitespace from lines, preserves leading indentation,
and collapses three or more consecutive blank lines into a single
blank line. Detects and preserves the dominant line ending style.
"""

from __future__ import annotations


class WhitespaceStripper:

    def strip_whitespace(self, content: str) -> str:
        if not content:
            return content

        line_ending = self._detect_line_ending(content)
        normalized = content.replace("\r\n", "\n")
        lines = normalized.split("\n")

        output: list[str] = []
        consecutive_blanks = 0

        for i, raw_line in enumerate(lines):
            line = self._trim_trailing(raw_line)

            if len(line) == 0:
                consecutive_blanks += 1
                if consecutive_blanks <= 2:
                    if i > 0:
                        output.append(line_ending)
            else:
                if consecutive_blanks >= 3 and output:
                    # We emitted newlines for blank counts 1 and 2.
                    # Remove the extra one so only 1 blank line remains.
                    if output and output[-1] == line_ending:
                        output.pop()

                consecutive_blanks = 0
                if i > 0:
                    output.append(line_ending)
                output.append(line)

        return "".join(output)

    @staticmethod
    def _trim_trailing(line: str) -> str:
        end = len(line)
        while end > 0 and line[end - 1] in (" ", "\t"):
            end -= 1
        return line[:end] if end != len(line) else line

    @staticmethod
    def _detect_line_ending(content: str) -> str:
        return "\r\n" if "\r\n" in content else "\n"
