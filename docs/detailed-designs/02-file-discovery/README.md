# Feature 02: File Discovery — Detailed Design

## 1. Overview

### 1.1 Purpose

The File Discovery feature is responsible for recursively walking a repository directory tree and returning an ordered list of source files that match the inclusion criteria. It is the first step in the aggregation pipeline — producing the list of files that the Code Aggregation feature (Feature 03) will consume.

### 1.2 Actors

| Actor | Description |
|-------|-------------|
| AggregateCommandHandler | The orchestrator that invokes file discovery as part of the aggregation pipeline. |

### 1.3 Scope

This design covers:
- Recursive directory traversal
- File extension filtering (inclusion allowlist)
- Hardcoded directory exclusions
- User-specified additional directory exclusions (`--ignore`)
- `.gitignore` pattern matching (root and nested)
- Symlink safety (not following links that escape the repository)
- Result sorting (case-insensitive alphabetical)

### 1.4 Requirements Traceability

| Requirement | Summary |
|-------------|---------|
| L1-002 | File Discovery |
| L2-006 | Recursive discovery with extension filtering |
| L2-007 | Hardcoded directory exclusions |
| L2-008 | `.gitignore` respect |
| L2-009 | Alphabetical sorting (case-insensitive) |
| L2-020 | Symlink safety |
| L2-021 | Large repo bounded-memory traversal |

---

## 2. Architecture

### 2.1 C4 Component Diagram

![C4 Component](diagrams/c4_component.png)

The `FileDiscoveryService` sits in the Services Layer. It is called by the `AggregateCommandHandler` and interacts with the file system to walk directories and read `.gitignore` files. It depends on the `pathspec` library for gitignore pattern matching.

---

## 3. Component Details

### 3.1 FileDiscoveryService

**Location:** `aggregate/services/file_discovery.py`

**Responsibility:** Given a repository root path and optional ignore list, discover all source files matching the inclusion criteria and return them sorted.

**Class constants:**

| Constant | Type | Value |
|----------|------|-------|
| `INCLUDED_EXTENSIONS` | `frozenset[str]` | `{".ts", ".html", ".scss", ".css", ".cs", ".csproj", ".sln", ".json", ".yaml", ".yml"}` |
| `EXCLUDED_DIRECTORIES` | `frozenset[str]` | `{"node_modules", "dist", "bin", "obj", ".git"}` |

**Methods:**

| Method | Signature | Description |
|--------|-----------|-------------|
| `discover_files` | `(repository_path: str, additional_ignore: list[str] \| None = None) -> list[str]` | Main entry point. Returns sorted list of absolute file paths. |
| `_build_gitignore_spec` | `(root_path: str) -> pathspec.PathSpec \| None` | Collects all `.gitignore` files, parses patterns with relative-dir prefixes, returns a combined `PathSpec`. Returns `None` if no `.gitignore` found. |
| `_is_symlink_escape` | `(link_path: str, root_path: str) -> bool` | Returns `True` if the symlink target resolves outside the repository root. |

**Dependencies:**

| Dependency | Type | Purpose |
|------------|------|---------|
| `pathspec` | External library (`pip install pathspec`) | Gitignore-compatible pattern matching |
| `logging.Logger` | Standard library | Progress and debug logging |

### 3.2 External Dependency: `pathspec`

The `pathspec` library provides a `PathSpec` class that implements the full `.gitignore` specification. Key usage:

```python
import pathspec

spec = pathspec.PathSpec.from_lines("gitwildmatch", patterns)
if spec.match_file(relative_path):
    # File is ignored
```

This is preferred over a hand-rolled gitignore parser because the gitignore specification has many edge cases (negation patterns, directory-only patterns, anchored vs. unanchored, etc.).

---

## 4. Data Model

### 4.1 Class Diagram

![Class Diagram](diagrams/class_diagram.png)

### 4.2 Entity Descriptions

**FileDiscoveryService** — Stateless service class. The only state is the injected logger and the class constants. Thread-safe by design since it holds no mutable state.

---

## 5. Key Workflows

### 5.1 File Discovery Algorithm

![Sequence: Discovery](diagrams/sequence_discovery.png)

**Step-by-step:**

1. Resolve `repository_path` to absolute path.
2. Validate the directory exists.
3. Call `_build_gitignore_spec(root)` to load all `.gitignore` patterns.
4. Build a lowercase set from `additional_ignore` for fast lookup.
5. Walk the directory tree using `os.walk(root, followlinks=False)`:
   - For each directory in `dirs[:]` (mutable copy):
     - If `dir_name.lower()` is in `EXCLUDED_DIRECTORIES` → remove from `dirs` (prunes subtree).
     - If `dir_name.lower()` is in the additional ignore set → remove from `dirs`.
     - If the directory is a symlink and `_is_symlink_escape()` returns `True` → remove from `dirs`.
   - For each file in `files`:
     - Get extension via `os.path.splitext(file)[1].lower()`.
     - If extension not in `INCLUDED_EXTENSIONS` → skip.
     - Compute relative path from root using `os.path.relpath()`, normalize to forward slashes.
     - If `gitignore_spec` is not `None` and `spec.match_file(relative_path)` → skip.
     - Append absolute path to results list.
6. Sort results with `key=str.lower` (case-insensitive).
7. Return results.

**Key design decision:** Using `os.walk()` with in-place `dirs[:]` modification allows pruning entire subtrees before they are traversed, which is both memory-efficient and fast for large repositories (L2-021).

### 5.2 Gitignore Loading

![Sequence: Gitignore](diagrams/sequence_gitignore.png)

1. Walk the tree collecting all `.gitignore` file paths (skipping excluded directories).
2. For each `.gitignore` file:
   - Read all lines.
   - Skip blank lines and comments (lines starting with `#`).
   - Compute the relative directory path of the `.gitignore` from root.
   - Prefix each pattern with the relative directory path (for nested `.gitignore` files).
   - Collect all prefixed patterns.
3. Create a `pathspec.PathSpec.from_lines("gitwildmatch", all_patterns)`.
4. Return the `PathSpec` (or `None` if no patterns were collected).

---

## 6. Security Considerations

### 6.1 Symlink Safety (L2-020)

The `os.walk()` call uses `followlinks=False` (the default), which prevents automatic symlink traversal. Additionally, for each directory encountered:
- `os.path.islink(dir_path)` checks if it is a symlink.
- If it is, `os.path.realpath(dir_path)` resolves the target.
- If the resolved target does not start with the resolved root path, the directory is pruned.

This prevents a malicious repository from using symlinks to cause the tool to read files outside the repository boundary (e.g., `/etc/passwd`).

### 6.2 Large Repository Handling (L2-021)

- `os.walk()` is a generator — it does not load the entire directory tree into memory.
- Pruning excluded directories via `dirs[:]` modification prevents walking into `node_modules` (which can contain hundreds of thousands of files).
- The results list grows linearly with the number of matched files, which is bounded by the number of source files (typically small compared to total files in a repo with `node_modules`).

---

## 7. Open Questions

| ID | Question | Status |
|----|----------|--------|
| OQ-01 | Should the tool support negation patterns in `.gitignore` (e.g., `!important.json`)? | **Resolved:** Yes — `pathspec` handles these automatically. |
| OQ-02 | Should the `INCLUDED_EXTENSIONS` set be configurable? | **Open:** Not in current requirements. Could be a future enhancement. |
| OQ-03 | Should files matching `.gitignore` be logged at DEBUG level for troubleshooting? | **Open:** Recommended for diagnosability. |
