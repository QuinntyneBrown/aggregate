# Acceptance Tests
# Traces to: L2-010, L2-011, L2-012, L2-018
# Description: Verify output format, UTF-8 encoding, directory creation,
#   and summary statistics

import os

import pytest

from aggregate.services.code_aggregator import CodeAggregatorService, AggregationResult
from aggregate.services.comment_stripper import CommentStripper
from aggregate.services.whitespace_stripper import WhitespaceStripper


@pytest.fixture
def service():
    return CodeAggregatorService(CommentStripper(), WhitespaceStripper())


class TestOutputFormat:
    """L2-010: Output file format with delimiters."""

    def test_single_file_delimiters(self, tmp_path, service):
        src = tmp_path / "repo" / "src"
        src.mkdir(parents=True)
        (src / "app.ts").write_text('console.log("hi");\n')
        out = tmp_path / "out.txt"

        service.aggregate(
            files=[str(src / "app.ts")],
            repository_path=str(tmp_path / "repo"),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        content = out.read_text()
        assert '=== FILE: src/app.ts ===' in content
        assert '=== END FILE: src/app.ts ===' in content
        assert 'console.log("hi");' in content

    def test_blank_line_between_files(self, tmp_path, service):
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "a.ts").write_text("a\n")
        (repo / "b.ts").write_text("b\n")
        out = tmp_path / "out.txt"

        service.aggregate(
            files=[str(repo / "a.ts"), str(repo / "b.ts")],
            repository_path=str(repo),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        content = out.read_text()
        # Exactly one blank line between END FILE and next FILE
        assert "=== END FILE: a.ts ===\n\n=== FILE: b.ts ===" in content

    def test_no_trailing_blank_after_last(self, tmp_path, service):
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "a.ts").write_text("a\n")
        out = tmp_path / "out.txt"

        service.aggregate(
            files=[str(repo / "a.ts")],
            repository_path=str(repo),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        content = out.read_text()
        assert content.endswith("=== END FILE: a.ts ===\n")

    def test_newline_appended_if_missing(self, tmp_path, service):
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "a.ts").write_text("no newline at end")
        out = tmp_path / "out.txt"

        service.aggregate(
            files=[str(repo / "a.ts")],
            repository_path=str(repo),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        content = out.read_text()
        assert "no newline at end\n=== END FILE:" in content

    def test_forward_slash_paths(self, tmp_path, service):
        sub = tmp_path / "repo" / "src" / "lib"
        sub.mkdir(parents=True)
        (sub / "util.ts").write_text("x\n")
        out = tmp_path / "out.txt"

        service.aggregate(
            files=[str(sub / "util.ts")],
            repository_path=str(tmp_path / "repo"),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        content = out.read_text()
        assert "src/lib/util.ts" in content
        assert "\\" not in content.split("===")[1]  # No backslashes in path


class TestUtf8Encoding:
    """L2-011: Output file encoding."""

    def test_unicode_preserved(self, tmp_path, service):
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "app.ts").write_text('const msg = "héllo";\n', encoding="utf-8")
        out = tmp_path / "out.txt"

        service.aggregate(
            files=[str(repo / "app.ts")],
            repository_path=str(repo),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        content = out.read_text(encoding="utf-8")
        assert "héllo" in content


class TestOutputDirectoryCreation:
    """L2-012: Output directory creation."""

    def test_creates_nested_output_dir(self, tmp_path, service):
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "app.ts").write_text("x\n")
        out = tmp_path / "reports" / "output" / "codebase.txt"

        service.aggregate(
            files=[str(repo / "app.ts")],
            repository_path=str(repo),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        assert out.exists()


class TestSummaryStatistics:
    """L2-018: Summary statistics."""

    def test_aggregation_result_counts(self, tmp_path, service):
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "a.ts").write_text("line1\nline2\n")
        (repo / "b.ts").write_text("line3\n")
        out = tmp_path / "out.txt"

        result = service.aggregate(
            files=[str(repo / "a.ts"), str(repo / "b.ts")],
            repository_path=str(repo),
            output_path=str(out),
            strip_comments=False,
            strip_whitespace=False,
        )

        assert result.file_count == 2
        assert result.total_lines > 0
        assert result.output_size > 0

    def test_format_file_size_bytes(self):
        assert CodeAggregatorService.format_file_size(512) == "512 bytes"

    def test_format_file_size_kb(self):
        assert CodeAggregatorService.format_file_size(4300) == "4.2 KB"

    def test_format_file_size_mb(self):
        assert CodeAggregatorService.format_file_size(1_572_864) == "1.5 MB"
