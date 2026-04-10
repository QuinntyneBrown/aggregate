# Feature 01: CLI Interface & Orchestration - Detailed Design

## 1. Overview

### 1.1 Purpose

This document describes the detailed design for the CLI interface and orchestration layer of the `aggregate` tool. The `aggregate` tool is a Python CLI utility that recursively discovers source files within a repository and concatenates their contents into a single output file suitable for LLM consumption. This feature covers argument parsing, input validation, command orchestration, error handling, and summary reporting.

### 1.2 Actors

| Actor | Description |
|-------|-------------|
| Developer | A human user who invokes `aggregate` from a terminal to produce an aggregated codebase file. |

### 1.3 Scope

This design covers:
- CLI argument parsing and validation (`cli.py`)
- Command orchestration and service coordination (`handler.py`)
- Entry point wiring (`__main__.py`)
- Error handling strategy and exit code conventions
- Path and symlink security validation

This design does **not** cover:
- File discovery logic (Feature 02)
- Code aggregation and output formatting (Feature 03)
- Comment stripping (Feature 04)
- Whitespace stripping (Feature 05)

### 1.4 Requirements Traceability

| Requirement | Summary |
|-------------|---------|
| L1-001 | CLI Interface |
| L1-006 | Error Handling and Reporting |
| L1-007 | Input Validation and Security |
| L2-001 | `--path` option (required) |
| L2-002 | `--output` option (default: `codebase.txt`) |
| L2-003 | `--strip-comments` / `--no-strip-comments` (default: strip enabled) |
| L2-004 | `--strip-whitespace` / `--no-strip-whitespace` (default: strip enabled) |
| L2-005 | `--ignore` option (repeatable) |
| L2-017 | Non-existent path error handling |
| L2-018 | Summary statistics logging |
| L2-019 | Exit code 0 success, 1 error |
| L2-020 | Path traversal prevention, symlink safety, output path validation |
| L2-022 | Graceful exception handling |

---

## 2. Architecture

### 2.1 C4 Context Diagram

The context diagram shows the `aggregate` tool in relation to external actors and systems.

![C4 Context Diagram](diagrams/c4_context.png)

**Key relationships:**
- The Developer invokes the CLI tool from a terminal.
- The CLI tool reads source files from the repository file system.
- The CLI tool writes the aggregated output to a file on the file system.

*Source: [diagrams/c4_context.puml](diagrams/c4_context.puml)*

### 2.2 C4 Container Diagram

The container diagram shows the major runtime containers within the system boundary.

![C4 Container Diagram](diagrams/c4_container.png)

**Containers:**
- **CLI Application (Python)** -- The single executable process. Contains the argument parser, command handler, and services layer.
- **File System** -- The external storage where repositories live and output files are written.

*Source: [diagrams/c4_container.puml](diagrams/c4_container.puml)*

### 2.3 C4 Component Diagram

The component diagram shows the internal components of the CLI Application container.

![C4 Component Diagram](diagrams/c4_component.png)

**Components:**
- `__main__.py` -- Entry point. Wires argument parsing to command handling and translates the handler result into a `sys.exit()` call.
- `cli.py` -- Argument parsing (`build_parser()`), the `AggregateCommand` dataclass, and input validation (`validate_inputs()`).
- `handler.py` -- `AggregateCommandHandler` that orchestrates the full pipeline: validate, discover, aggregate, report.
- `FileDiscoveryService` -- Discovers files in the repository (defined in Feature 02).
- `CodeAggregatorService` -- Aggregates file contents into a single output (defined in Feature 03).
- `CommentStripper` -- Strips comments from source files (defined in Feature 04).
- `WhitespaceStripper` -- Strips excessive whitespace (defined in Feature 05).

*Source: [diagrams/c4_component.puml](diagrams/c4_component.puml)*

---

## 3. Component Details

### 3.1 `__main__.py` -- Entry Point

**Location:** `aggregate/__main__.py`

**Responsibilities:**
1. Import `build_parser` from `cli.py` and `AggregateCommandHandler` from `handler.py`.
2. Call `build_parser().parse_args()` to obtain parsed arguments.
3. Construct an `AggregateCommand` from the parsed namespace.
4. Instantiate `AggregateCommandHandler` with the required service dependencies.
5. Call `handler.execute(command)` and capture the integer return code.
6. Call `sys.exit(return_code)`.

**Error handling:**
- If `argparse` encounters a missing required argument (`--path`), it prints usage and exits with code 2 (argparse default behavior). This is acceptable per L2-001.
- All other exceptions are caught within `handler.execute()`. The `__main__` module contains a top-level `try/except` as a safety net that logs the error and exits with code 1.

**Design decisions:**
- The `__main__.py` module is intentionally thin. It contains no business logic, only wiring.
- Using `__main__.py` allows invocation via `python -m aggregate`.

### 3.2 `cli.py` -- Argument Parsing and Validation

**Location:** `aggregate/cli.py`

**Key elements:**

#### `build_parser() -> argparse.ArgumentParser`

Creates and returns a configured `ArgumentParser` with the following arguments:

| Argument | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `--path` | `str` | Yes | -- | Root directory of the repository to scan. |
| `--output` | `str` | No | `codebase.txt` | Output file path for the aggregated result. |
| `--strip-comments` / `--no-strip-comments` | `bool` | No | `True` | Enable/disable comment stripping. Uses `argparse.BooleanOptionalAction`. |
| `--strip-whitespace` / `--no-strip-whitespace` | `bool` | No | `True` | Enable/disable whitespace stripping. Uses `argparse.BooleanOptionalAction`. |
| `--ignore` | `list[str]` | No | `[]` | Additional directory names to exclude. Repeatable via `nargs="+"` with `action="append"`. |

#### `AggregateCommand` dataclass

```python
@dataclasses.dataclass(frozen=True)
class AggregateCommand:
    path: str               # Resolved absolute path to repository root
    output: str             # Resolved absolute path to output file
    strip_comments: bool    # Whether to strip comments
    strip_whitespace: bool  # Whether to strip whitespace
    ignore: list[str]       # Additional directory names to exclude
```

The dataclass is frozen (immutable) to prevent accidental mutation after construction.

#### `validate_inputs(args: argparse.Namespace) -> AggregateCommand`

Performs the following validations:

1. **Path resolution:** Resolves `--path` to an absolute path via `pathlib.Path.resolve()`.
2. **Path existence:** Checks that the resolved path exists and is a directory. If not, raises `SystemExit` with an error message (L2-017).
3. **Symlink safety:** If `--path` is a symlink, resolves it and logs a warning. The resolved path is used for all subsequent operations.
4. **Output path resolution:** Resolves `--output` to an absolute path.
5. **Output parent validation:** Checks that the parent directory of the output path either exists or can be created. Validates that the output path does not point to a system-critical location (e.g., checks that it is not under well-known system directories).
6. **Ignore list flattening:** Flattens the nested list from `append`/`nargs="+"` into a single flat list of directory names.

Returns an `AggregateCommand` instance with all validated and resolved values.

### 3.3 `handler.py` -- Command Orchestration

**Location:** `aggregate/handler.py`

**Key elements:**

#### `AggregateCommandHandler`

```python
class AggregateCommandHandler:
    def __init__(
        self,
        discovery_service: FileDiscoveryService,
        aggregator_service: CodeAggregatorService,
        logger: logging.Logger | None = None,
    ) -> None: ...

    def execute(self, command: AggregateCommand) -> int: ...
```

**`execute(command)` flow:**

1. **Discover files:** Call `self.discovery_service.discover(command.path, command.ignore)` to get a sorted list of file paths.
2. **Aggregate files:** Call `self.aggregator_service.aggregate(files, command)` to write the aggregated output.
3. **Log summary:** Log the summary statistics (file count, line count, output file size) per L2-018.
4. **Return 0** on success.

**Error handling within `execute()`:**

- All exceptions are caught with a broad `except Exception` at the top level of `execute()`.
- The exception message is logged via `self.logger.error(...)`.
- The method returns `1` on any exception.
- No raw tracebacks are printed to stdout/stderr (L2-022). The traceback is logged at `DEBUG` level for diagnostic purposes.

**Dependency injection:**

The handler receives its service dependencies via constructor injection. This enables:
- Unit testing with mock services.
- Loose coupling between the orchestration layer and implementation details.

---

## 4. Data Model

### 4.1 Class Diagram

![Class Diagram](diagrams/class_diagram.png)

*Source: [diagrams/class_diagram.puml](diagrams/class_diagram.puml)*

### 4.2 `AggregateCommand` Fields

| Field | Type | Source | Validation |
|-------|------|--------|------------|
| `path` | `str` | `--path` argument, resolved to absolute | Must exist, must be a directory, symlinks resolved |
| `output` | `str` | `--output` argument, resolved to absolute | Parent directory must be writable or creatable |
| `strip_comments` | `bool` | `--strip-comments` / `--no-strip-comments` | None (argparse handles) |
| `strip_whitespace` | `bool` | `--strip-whitespace` / `--no-strip-whitespace` | None (argparse handles) |
| `ignore` | `list[str]` | `--ignore` values, flattened | None (all strings accepted) |

---

## 5. Key Workflows

### 5.1 Main Execution Flow (Happy Path)

![Sequence: Main Flow](diagrams/sequence_main_flow.png)

1. Developer invokes `python -m aggregate --path /repo`.
2. `__main__.py` calls `build_parser().parse_args()`.
3. `__main__.py` calls `validate_inputs(args)` which returns an `AggregateCommand`.
4. `__main__.py` constructs an `AggregateCommandHandler` with service instances.
5. `__main__.py` calls `handler.execute(command)`.
6. Handler calls `FileDiscoveryService.discover()` to get the list of files.
7. Handler calls `CodeAggregatorService.aggregate()` to write the output.
8. Handler logs summary statistics (file count, line count, file size).
9. Handler returns `0`.
10. `__main__.py` calls `sys.exit(0)`.

*Source: [diagrams/sequence_main_flow.puml](diagrams/sequence_main_flow.puml)*

### 5.2 Error Handling Flow

![Sequence: Error Flow](diagrams/sequence_error_flow.png)

1. Developer invokes `python -m aggregate --path /nonexistent`.
2. `__main__.py` calls `build_parser().parse_args()`.
3. `__main__.py` calls `validate_inputs(args)`.
4. If path validation fails, `validate_inputs` raises `SystemExit(1)` with an error message.
5. Alternatively, if validation passes but an exception occurs during `handler.execute()`:
   a. The exception is caught inside `execute()`.
   b. The error message is logged.
   c. Handler returns `1`.
6. `__main__.py` calls `sys.exit(1)`.

**Safety net:** A top-level `try/except` in `__main__.py` catches any exception that escapes the handler, logs it, and exits with code 1. This ensures no raw tracebacks reach the user (L2-022).

*Source: [diagrams/sequence_error_flow.puml](diagrams/sequence_error_flow.puml)*

---

## 6. API Contracts

### 6.1 CLI Argument Specification

```
usage: aggregate [-h] --path PATH [--output OUTPUT]
                 [--strip-comments | --no-strip-comments]
                 [--strip-whitespace | --no-strip-whitespace]
                 [--ignore IGNORE [IGNORE ...]]
```

| Argument | Short | Required | Default | Description |
|----------|-------|----------|---------|-------------|
| `--path` | -- | Yes | -- | Root directory of the repository to scan. |
| `--output` | -- | No | `codebase.txt` | Path for the aggregated output file. |
| `--strip-comments` | -- | No | Enabled | Enable comment stripping. |
| `--no-strip-comments` | -- | No | -- | Disable comment stripping. |
| `--strip-whitespace` | -- | No | Enabled | Enable whitespace stripping. |
| `--no-strip-whitespace` | -- | No | -- | Disable whitespace stripping. |
| `--ignore` | -- | No | `[]` | Additional directories to exclude. Repeatable. Accepts multiple values per flag. |

### 6.2 Exit Codes

| Code | Meaning |
|------|---------|
| `0` | Successful aggregation. |
| `1` | Error (invalid input, I/O failure, unexpected exception). |
| `2` | Usage error (missing required arguments -- argparse default). |

### 6.3 Logging Output

All output is produced via the Python `logging` module. The default log level is `INFO`.

| Level | Usage |
|-------|-------|
| `INFO` | Summary statistics, progress messages. |
| `WARNING` | Symlink resolution warnings, skipped files. |
| `ERROR` | Validation failures, I/O errors, unrecoverable exceptions. |
| `DEBUG` | Full tracebacks for diagnostics (not shown by default). |

### 6.4 Summary Statistics Format (L2-018)

After successful aggregation, the tool logs:

```
Processed {file_count} files, {line_count} lines. Output: {output_path} ({file_size})
```

File size formatting rules:
- Less than 1024 bytes: `{n} bytes`
- 1024 bytes to less than 1 MB: `{n:.1f} KB`
- 1 MB or greater: `{n:.1f} MB`

---

## 7. Security Considerations

### 7.1 Path Traversal Prevention (L2-020)

- The `--path` argument is resolved to an absolute path using `pathlib.Path.resolve()`, which normalizes `..` segments and resolves symlinks.
- After resolution, the path is checked to confirm it is an existing directory.

### 7.2 Symlink Safety (L2-020)

- During file discovery (Feature 02), symbolic links that resolve to targets outside the repository root directory are not followed.
- The `validate_inputs()` function resolves the root path so that the canonical path is used for all boundary checks.
- This prevents an attacker from placing symlinks in a repository that point to sensitive system files.

### 7.3 Output Path Validation (L2-020)

- The `--output` path is resolved to an absolute path.
- The parent directory is validated to ensure it exists or can be created.
- The implementation should check that the resolved output path is not under well-known system directories (e.g., `/etc`, `/usr`, `C:\Windows`). This is a best-effort defense; the tool runs with the invoking user's permissions, so OS-level protections are the primary safeguard.

### 7.4 Graceful Exception Handling (L2-022)

- No raw Python tracebacks are shown to the user at any log level visible by default.
- Full tracebacks are logged at `DEBUG` level for developer diagnostics.
- All exceptions are caught and mapped to a human-readable error message and exit code 1.

---

## 8. Open Questions

| ID | Question | Status |
|----|----------|--------|
| OQ-01 | Should `--path` accept a default of the current working directory instead of being required? The .NET original requires it explicitly. | **Resolved:** Keep `--path` as required to match the .NET tool behavior. |
| OQ-02 | Should the `--ignore` option support glob patterns (e.g., `*.tmp`) in addition to directory names? | **Open:** Current design only supports directory names. Glob support could be added in a future iteration. |
| OQ-03 | Should the tool support a `--verbose` or `--debug` flag to set log level? | **Open:** Not in current requirements. Could be added as a future enhancement without breaking changes. |
| OQ-04 | Should output path validation reject writing to the repository root itself (to avoid overwriting source files)? | **Open:** Worth considering as a safety measure. |
