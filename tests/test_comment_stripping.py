# Acceptance Tests
# Traces to: L2-013, L2-014
# Description: Verify C-style and HTML comment stripping with string
#   literal preservation

import pytest

from aggregate.services.comment_stripper import CommentStripper


@pytest.fixture
def stripper():
    return CommentStripper()


class TestCStyleComments:
    """L2-013: C-style comment removal."""

    def test_single_line_comment_removed(self, stripper):
        result = stripper.strip_comments("const x = 1; // inline comment\n", ".ts")
        assert "// inline comment" not in result
        assert "const x = 1; " in result

    def test_multi_line_comment_removed(self, stripper):
        result = stripper.strip_comments("/* block comment */int y = 2;", ".cs")
        assert "/* block comment */" not in result
        assert "int y = 2;" in result

    def test_string_literal_preserved_double_quotes(self, stripper):
        result = stripper.strip_comments('const s = "// not a comment";', ".ts")
        assert '"// not a comment"' in result

    def test_string_literal_preserved_single_quotes(self, stripper):
        result = stripper.strip_comments("const s = '/* not a comment */';", ".ts")
        assert "'/* not a comment */'" in result

    def test_template_literal_preserved(self, stripper):
        result = stripper.strip_comments("const s = `/* not a comment */`;", ".ts")
        assert "`/* not a comment */`" in result

    def test_json_passthrough(self, stripper):
        content = '{"key": "value"} // comment'
        result = stripper.strip_comments(content, ".json")
        assert result == content

    def test_yaml_passthrough(self, stripper):
        content = "key: value  # comment"
        result = stripper.strip_comments(content, ".yaml")
        assert result == content

    @pytest.mark.parametrize("ext", [".cs", ".ts", ".js", ".scss", ".css"])
    def test_all_c_style_extensions(self, stripper, ext):
        result = stripper.strip_comments("x = 1; // gone\n", ext)
        assert "// gone" not in result

    def test_multiline_comment_spanning_lines(self, stripper):
        code = "before /* start\nmiddle\nend */ after"
        result = stripper.strip_comments(code, ".ts")
        assert "before " in result
        assert " after" in result
        assert "middle" not in result

    def test_escaped_quote_in_string(self, stripper):
        code = r'const s = "escaped \" // still string";'
        result = stripper.strip_comments(code, ".ts")
        assert "escaped" in result


class TestHtmlComments:
    """L2-014: HTML comment removal."""

    def test_inline_html_comment(self, stripper):
        result = stripper.strip_comments("<div><!-- hidden --></div>", ".html")
        assert result == "<div></div>"

    def test_multiline_html_comment(self, stripper):
        code = "<div><!--\nmultiline\ncomment\n--></div>"
        result = stripper.strip_comments(code, ".html")
        assert result == "<div></div>"

    def test_empty_content(self, stripper):
        assert stripper.strip_comments("", ".ts") == ""
        assert stripper.strip_comments("", ".html") == ""
