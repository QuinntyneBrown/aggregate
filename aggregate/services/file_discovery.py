"""File discovery service.

Recursively walks a repository directory, filtering by supported
extensions, respecting .gitignore rules, and excluding well-known
non-source directories.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

import pathspec


class FileDiscoveryService:

    INCLUDED_EXTENSIONS: frozenset[str] = frozenset(
        {".ts", ".html", ".scss", ".css", ".cs", ".csproj", ".sln",
         ".json", ".yaml", ".yml"}
    )

    EXCLUDED_DIRECTORIES: frozenset[str] = frozenset(
        {"node_modules", "dist", "bin", "obj", ".git"}
    )

    def __init__(self, logger: Optional[logging.Logger] = None) -> None:
        self._logger = logger or logging.getLogger(__name__)

    def discover_files(
        self,
        repository_path: str,
        additional_ignore: Optional[list[str]] = None,
    ) -> list[str]:
        root = os.path.realpath(os.path.abspath(repository_path))

        if not os.path.isdir(root):
            self._logger.warning("Repository path does not exist: %s", root)
            return []

        self._logger.info("Discovering files in %s", root)

        gitignore_spec = self._build_gitignore_spec(root)

        user_ignore: set[str] | None = None
        if additional_ignore:
            user_ignore = {d.lower() for d in additional_ignore}

        results: list[str] = []

        for dirpath, dirs, files in os.walk(root, followlinks=False):
            # Prune excluded directories in-place
            dirs[:] = [
                d for d in dirs
                if not self._should_exclude_dir(d, dirpath, root, user_ignore)
            ]

            for filename in files:
                ext = os.path.splitext(filename)[1].lower()
                if ext not in self.INCLUDED_EXTENSIONS:
                    continue

                full_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(full_path, root).replace("\\", "/")

                if gitignore_spec is not None and gitignore_spec.match_file(rel_path):
                    self._logger.debug("Excluded by .gitignore: %s", rel_path)
                    continue

                results.append(full_path.replace("\\", "/"))

        results.sort(key=str.lower)
        self._logger.info("Discovered %d files", len(results))
        return results

    def _should_exclude_dir(
        self,
        dirname: str,
        dirpath: str,
        root: str,
        user_ignore: set[str] | None,
    ) -> bool:
        lower = dirname.lower()

        if lower in self.EXCLUDED_DIRECTORIES:
            return True

        if user_ignore is not None and lower in user_ignore:
            self._logger.debug("Excluded by --ignore: %s", dirname)
            return True

        full_dir = os.path.join(dirpath, dirname)
        if os.path.islink(full_dir):
            real = os.path.realpath(full_dir)
            if not real.startswith(root + os.sep) and real != root:
                self._logger.debug("Symlink escape blocked: %s -> %s", full_dir, real)
                return True

        return False

    def _build_gitignore_spec(self, root: str) -> pathspec.PathSpec | None:
        all_patterns: list[str] = []

        for dirpath, dirs, files in os.walk(root, followlinks=False):
            # Skip excluded directories
            dirs[:] = [
                d for d in dirs if d.lower() not in self.EXCLUDED_DIRECTORIES
            ]

            if ".gitignore" not in files:
                continue

            gitignore_path = os.path.join(dirpath, ".gitignore")
            rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
            if rel_dir == ".":
                rel_dir = ""

            try:
                with open(gitignore_path, "r", encoding="utf-8") as f:
                    for line in f:
                        trimmed = line.strip()
                        if not trimmed or trimmed.startswith("#"):
                            continue

                        if rel_dir:
                            if trimmed.startswith("/"):
                                all_patterns.append(rel_dir + trimmed)
                            else:
                                all_patterns.append(rel_dir + "/" + trimmed)
                        else:
                            all_patterns.append(trimmed)
            except OSError:
                self._logger.debug("Could not read %s", gitignore_path)

        if not all_patterns:
            return None

        return pathspec.PathSpec.from_lines("gitignore", all_patterns)
