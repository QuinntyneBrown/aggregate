# Acceptance Tests
# Traces to: L2-006, L2-007, L2-008, L2-009
# Description: Verify file discovery with extension filtering, directory
#   exclusions, .gitignore respect, and alphabetical sorting

import os

import pytest

from aggregate.services.file_discovery import FileDiscoveryService


@pytest.fixture
def service():
    return FileDiscoveryService()


class TestExtensionFiltering:
    """L2-006: Recursive discovery with extension filtering."""

    def test_includes_supported_extensions(self, tmp_path, service):
        (tmp_path / "app.ts").write_text("x")
        (tmp_path / "style.css").write_text("x")
        (tmp_path / "data.json").write_text("x")
        (tmp_path / "readme.md").write_text("x")  # not supported

        files = service.discover_files(str(tmp_path))
        names = [os.path.basename(f) for f in files]
        assert "app.ts" in names
        assert "style.css" in names
        assert "data.json" in names
        assert "readme.md" not in names

    def test_case_insensitive_extension(self, tmp_path, service):
        (tmp_path / "Component.TS").write_text("x")
        files = service.discover_files(str(tmp_path))
        assert len(files) == 1
        assert files[0].endswith("Component.TS")

    def test_deeply_nested_file(self, tmp_path, service):
        deep = tmp_path / "src" / "components" / "button"
        deep.mkdir(parents=True)
        (deep / "button.scss").write_text("x")
        files = service.discover_files(str(tmp_path))
        assert len(files) == 1
        assert "button.scss" in files[0]

    def test_all_supported_extensions(self, tmp_path, service):
        for ext in (".ts", ".html", ".scss", ".css", ".cs", ".csproj",
                     ".sln", ".json", ".yaml", ".yml"):
            (tmp_path / f"file{ext}").write_text("x")
        files = service.discover_files(str(tmp_path))
        assert len(files) == 10


class TestHardcodedExclusions:
    """L2-007: Hardcoded directory exclusions."""

    @pytest.mark.parametrize("dirname", [
        "node_modules", "dist", "bin", "obj", ".git"
    ])
    def test_excluded_directory(self, tmp_path, service, dirname):
        excluded = tmp_path / dirname
        excluded.mkdir()
        (excluded / "file.ts").write_text("x")
        (tmp_path / "keep.ts").write_text("x")

        files = service.discover_files(str(tmp_path))
        names = [os.path.basename(f) for f in files]
        assert "file.ts" not in names
        assert "keep.ts" in names

    def test_nested_excluded_directory(self, tmp_path, service):
        nested = tmp_path / "src" / "dist"
        nested.mkdir(parents=True)
        (nested / "bundle.ts").write_text("x")

        files = service.discover_files(str(tmp_path))
        assert len(files) == 0


class TestGitignore:
    """L2-008: .gitignore respect."""

    def test_gitignore_excludes_matching_files(self, tmp_path, service):
        (tmp_path / ".gitignore").write_text("generated.json\n")
        (tmp_path / "generated.json").write_text("{}")
        (tmp_path / "app.json").write_text("{}")

        files = service.discover_files(str(tmp_path))
        names = [os.path.basename(f) for f in files]
        assert "generated.json" not in names
        assert "app.json" in names

    def test_gitignore_directory_pattern(self, tmp_path, service):
        (tmp_path / ".gitignore").write_text("build/\n")
        build = tmp_path / "build"
        build.mkdir()
        (build / "output.json").write_text("{}")
        (tmp_path / "app.ts").write_text("x")

        files = service.discover_files(str(tmp_path))
        names = [os.path.basename(f) for f in files]
        assert "output.json" not in names
        assert "app.ts" in names

    def test_nested_gitignore(self, tmp_path, service):
        src = tmp_path / "src"
        src.mkdir()
        lib = tmp_path / "lib"
        lib.mkdir()
        (src / ".gitignore").write_text("temp.ts\n")
        (src / "temp.ts").write_text("x")
        (lib / "temp.ts").write_text("x")

        files = service.discover_files(str(tmp_path))
        names = [os.path.basename(f) for f in files]
        basepaths = [os.path.relpath(f, str(tmp_path)).replace("\\", "/") for f in files]
        assert "src/temp.ts" not in basepaths
        assert "lib/temp.ts" in basepaths

    def test_gitignore_comments_and_blanks_ignored(self, tmp_path, service):
        (tmp_path / ".gitignore").write_text("# this is a comment\n\n*.ts\n")
        (tmp_path / "app.ts").write_text("x")
        (tmp_path / "data.json").write_text("{}")

        files = service.discover_files(str(tmp_path))
        names = [os.path.basename(f) for f in files]
        assert "app.ts" not in names
        assert "data.json" in names


class TestSorting:
    """L2-009: Case-insensitive alphabetical sorting."""

    def test_case_insensitive_sort(self, tmp_path, service):
        for name in ("Zeta.ts", "alpha.ts", "Beta.ts"):
            (tmp_path / name).write_text("x")
        files = service.discover_files(str(tmp_path))
        basenames = [os.path.basename(f) for f in files]
        assert basenames == ["alpha.ts", "Beta.ts", "Zeta.ts"]
