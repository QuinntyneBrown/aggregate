# Acceptance Tests
# Traces to: L2-015, L2-016
# Description: Verify whitespace collapsing, trailing whitespace trimming,
#   and line ending preservation

import pytest

from aggregate.services.whitespace_stripper import WhitespaceStripper


@pytest.fixture
def stripper():
    return WhitespaceStripper()


class TestTrailingWhitespace:
    """L2-015: Trailing whitespace trimming."""

    def test_trailing_spaces_removed(self, stripper):
        result = stripper.strip_whitespace("const x = 1;   \n")
        assert "const x = 1;\n" == result

    def test_trailing_tabs_removed(self, stripper):
        result = stripper.strip_whitespace("const x = 1;\t\t\n")
        assert "const x = 1;\n" == result

    def test_leading_indentation_preserved(self, stripper):
        result = stripper.strip_whitespace("    const x = 1;\n")
        assert "    const x = 1;\n" == result

    def test_leading_indent_trailing_removed(self, stripper):
        result = stripper.strip_whitespace("    const x = 1;   \n")
        assert "    const x = 1;\n" == result


class TestBlankLineCollapsing:
    """L2-015: Blank line collapsing."""

    def test_five_blank_lines_collapsed_to_one(self, stripper):
        content = "line A\n\n\n\n\n\nline B\n"
        result = stripper.strip_whitespace(content)
        assert result == "line A\n\nline B\n"

    def test_single_blank_line_preserved(self, stripper):
        content = "line A\n\nline B\n"
        result = stripper.strip_whitespace(content)
        assert result == "line A\n\nline B\n"

    def test_two_blank_lines_preserved(self, stripper):
        content = "line A\n\n\nline B\n"
        result = stripper.strip_whitespace(content)
        assert result == "line A\n\n\nline B\n"

    def test_three_blank_lines_collapsed(self, stripper):
        content = "line A\n\n\n\nline B\n"
        result = stripper.strip_whitespace(content)
        assert result == "line A\n\nline B\n"


class TestLineEndingPreservation:
    """L2-016: Line ending preservation."""

    def test_crlf_preserved(self, stripper):
        content = "line A\r\n\r\nline B\r\n"
        result = stripper.strip_whitespace(content)
        assert "\r\n" in result
        assert result == "line A\r\n\r\nline B\r\n"

    def test_lf_preserved(self, stripper):
        content = "line A\n\nline B\n"
        result = stripper.strip_whitespace(content)
        assert "\r\n" not in result
        assert result == "line A\n\nline B\n"


class TestEdgeCases:

    def test_empty_content(self, stripper):
        assert stripper.strip_whitespace("") == ""

    def test_single_line_no_newline(self, stripper):
        result = stripper.strip_whitespace("hello   ")
        assert result == "hello"
