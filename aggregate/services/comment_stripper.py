"""Comment stripping service.

Removes C-style (//, /* */) and HTML (<!-- -->) comments from source
file content using a character-by-character state machine that preserves
string literals.
"""

from __future__ import annotations


class CommentStripper:

    C_STYLE_EXTENSIONS: frozenset[str] = frozenset(
        {".cs", ".ts", ".js", ".scss", ".css"}
    )

    def strip_comments(self, content: str, file_extension: str) -> str:
        if not content:
            return content

        ext = file_extension.lower()
        if ext in self.C_STYLE_EXTENSIONS:
            supports_templates = ext in (".ts", ".js")
            return self._strip_c_style_comments(content, supports_templates)
        elif ext == ".html":
            return self._strip_html_comments(content)
        else:
            return content

    def _strip_c_style_comments(
        self, content: str, supports_template_literals: bool
    ) -> str:
        output: list[str] = []
        i = 0
        length = len(content)

        while i < length:
            c = content[i]

            # String literals
            if c == '"' or c == "'" or (supports_template_literals and c == "`"):
                i = self._emit_string_literal(content, i, c, output)
                continue

            # Single-line comment: //
            if c == "/" and i + 1 < length and content[i + 1] == "/":
                i += 2
                while i < length and content[i] != "\n":
                    i += 1
                continue

            # Multi-line comment: /* ... */
            if c == "/" and i + 1 < length and content[i + 1] == "*":
                i += 2
                while i < length:
                    if content[i] == "*" and i + 1 < length and content[i + 1] == "/":
                        i += 2
                        break
                    i += 1
                continue

            # Normal character
            output.append(c)
            i += 1

        return "".join(output)

    @staticmethod
    def _emit_string_literal(
        content: str, start: int, quote_char: str, output: list[str]
    ) -> int:
        length = len(content)
        output.append(quote_char)
        i = start + 1

        while i < length:
            c = content[i]

            # Escaped character
            if c == "\\" and i + 1 < length:
                output.append(c)
                output.append(content[i + 1])
                i += 2
                continue

            # Closing quote
            if c == quote_char:
                output.append(c)
                return i + 1

            # Newline ends non-template literals (malformed input guard)
            if c == "\n" and quote_char != "`":
                output.append(c)
                return i + 1

            output.append(c)
            i += 1

        return i

    def _strip_html_comments(self, content: str) -> str:
        output: list[str] = []
        i = 0
        length = len(content)

        while i < length:
            if (
                i + 3 < length
                and content[i] == "<"
                and content[i + 1] == "!"
                and content[i + 2] == "-"
                and content[i + 3] == "-"
            ):
                i += 4
                while i < length:
                    if (
                        i + 2 < length
                        and content[i] == "-"
                        and content[i + 1] == "-"
                        and content[i + 2] == ">"
                    ):
                        i += 3
                        break
                    i += 1
                continue

            output.append(content[i])
            i += 1

        return "".join(output)
