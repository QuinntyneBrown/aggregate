# Acceptance Tests
# Traces to: L2-001, L2-002, L2-003, L2-004, L2-005, L2-017, L2-019
# Description: Verify CLI argument parsing, defaults, and validation

import os
import subprocess
import sys
import tempfile

import pytest


def run_cli(*args: str, cwd: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "aggregate", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


class TestPathOption:
    """L2-001: --path is required."""

    def test_missing_path_exits_nonzero(self):
        result = run_cli()
        assert result.returncode != 0

    def test_path_used_as_root(self, tmp_path):
        src = tmp_path / "src"
        src.mkdir()
        (src / "app.ts").write_text("const x = 1;")
        output = tmp_path / "out.txt"

        result = run_cli("--path", str(tmp_path), "--output", str(output),
                         "--no-strip-comments", "--no-strip-whitespace")
        assert result.returncode == 0
        assert output.exists()


class TestOutputOption:
    """L2-002: --output defaults to codebase.txt."""

    def test_default_output(self, tmp_path):
        (tmp_path / "app.ts").write_text("x")
        result = run_cli("--path", str(tmp_path),
                         "--no-strip-comments", "--no-strip-whitespace",
                         cwd=str(tmp_path))
        assert result.returncode == 0
        assert (tmp_path / "codebase.txt").exists()

    def test_custom_output(self, tmp_path):
        (tmp_path / "app.ts").write_text("x")
        out = tmp_path / "custom.txt"
        result = run_cli("--path", str(tmp_path), "--output", str(out),
                         "--no-strip-comments", "--no-strip-whitespace")
        assert result.returncode == 0
        assert out.exists()


class TestStripCommentsOption:
    """L2-003: --strip-comments / --no-strip-comments."""

    def test_default_strips_comments(self, tmp_path):
        (tmp_path / "app.ts").write_text("const x = 1; // comment\n")
        out = tmp_path / "out.txt"
        run_cli("--path", str(tmp_path), "--output", str(out),
                "--no-strip-whitespace")
        content = out.read_text()
        assert "// comment" not in content
        assert "const x = 1;" in content

    def test_no_strip_comments_preserves(self, tmp_path):
        (tmp_path / "app.ts").write_text("const x = 1; // comment\n")
        out = tmp_path / "out.txt"
        run_cli("--path", str(tmp_path), "--output", str(out),
                "--no-strip-comments", "--no-strip-whitespace")
        content = out.read_text()
        assert "// comment" in content


class TestStripWhitespaceOption:
    """L2-004: --strip-whitespace / --no-strip-whitespace."""

    def test_default_strips_whitespace(self, tmp_path):
        (tmp_path / "app.ts").write_text("x   \n\n\n\n\ny\n")
        out = tmp_path / "out.txt"
        run_cli("--path", str(tmp_path), "--output", str(out),
                "--no-strip-comments")
        content = out.read_text()
        # Trailing spaces should be gone
        assert "x   " not in content

    def test_no_strip_whitespace_preserves(self, tmp_path):
        (tmp_path / "app.ts").write_text("x   \n")
        out = tmp_path / "out.txt"
        run_cli("--path", str(tmp_path), "--output", str(out),
                "--no-strip-comments", "--no-strip-whitespace")
        content = out.read_text()
        assert "x   " in content


class TestIgnoreOption:
    """L2-005: --ignore excludes additional directories."""

    def test_ignore_single(self, tmp_path):
        cov = tmp_path / "coverage"
        cov.mkdir()
        (cov / "report.json").write_text("{}")
        (tmp_path / "app.ts").write_text("x")
        out = tmp_path / "out.txt"

        run_cli("--path", str(tmp_path), "--output", str(out),
                "--ignore", "coverage",
                "--no-strip-comments", "--no-strip-whitespace")
        content = out.read_text()
        assert "coverage" not in content
        assert "app.ts" in content

    def test_ignore_multiple(self, tmp_path):
        for d in ("coverage", ".vscode"):
            p = tmp_path / d
            p.mkdir()
            (p / "data.json").write_text("{}")
        (tmp_path / "app.ts").write_text("x")
        out = tmp_path / "out.txt"

        run_cli("--path", str(tmp_path), "--output", str(out),
                "--ignore", "coverage", ".vscode",
                "--no-strip-comments", "--no-strip-whitespace")
        content = out.read_text()
        assert "coverage" not in content
        assert ".vscode" not in content


class TestNonExistentPath:
    """L2-017: Non-existent path exits with code 1."""

    def test_nonexistent_path_exits_1(self):
        result = run_cli("--path", "/nonexistent/path/that/does/not/exist")
        assert result.returncode == 1


class TestExitCodes:
    """L2-019: Exit code conventions."""

    def test_success_exit_0(self, tmp_path):
        (tmp_path / "app.ts").write_text("x")
        out = tmp_path / "out.txt"
        result = run_cli("--path", str(tmp_path), "--output", str(out))
        assert result.returncode == 0

    def test_error_exit_nonzero(self):
        result = run_cli("--path", "/no/such/dir")
        assert result.returncode != 0
