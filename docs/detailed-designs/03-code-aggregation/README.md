# Feature 03: Code Aggregation — Detailed Design

## 1. Overview

### 1.1 Purpose

The Code Aggregation feature reads a list of discovered source files and writes their contents into a single output file with clear delimiters. This is the core output-producing step of the pipeline. It optionally applies comment stripping and whitespace stripping to each file's content before writing.

### 1.2 Scope

This design covers:
- Reading each discovered file
- Applying optional comment stripping and whitespace stripping
- Writing delimited output (`=== FILE: path ===` / `=== END FILE: path ===`)
- UTF-8 encoding
- Output directory creation
- Computing summary statistics (file count, line count, file size)

### 1.3 Requirements Traceability

| Requirement | Summary |
|-------------|---------|
| L1-003 | Code Aggregation |
| L2-010 | Output format with delimiters |
| L2-011 | UTF-8 encoding |
| L2-012 | Output directory creation |
| L2-018 | Summary statistics (shared with CLI) |
| L2-021 | Large file safety |

---

## 2. Architecture

### 2.1 C4 Component Diagram

![C4 Component](diagrams/c4_component.png)

The `CodeAggregatorService` is called by the handler. It depends on `CommentStripper` and `WhitespaceStripper` for optional content processing, and writes to the file system.

---

## 3. Component Details

### 3.1 CodeAggregatorService

**Location:** `aggregate/services/code_aggregator.py`

**Responsibility:** Read discovered files, optionally process their content, and write the aggregated output with delimiters and statistics.

**Constructor parameters:**

| Parameter | Type | Purpose |
|-----------|------|---------|
| `comment_stripper` | `CommentStripper` | Strips comments from file content |
| `whitespace_stripper` | `WhitespaceStripper` | Collapses whitespace in file content |
| `logger` | `logging.Logger` | Logging |

**Methods:**

| Method | Signature | Description |
|--------|-----------|-------------|
| `aggregate` | `(files: list[str], repo_path: str, output_path: str, strip_comments: bool, strip_whitespace: bool) -> AggregationResult` | Main entry point. Writes output file and returns statistics. |
| `_count_lines` | `(content: str) -> int` | Counts newlines in content. Empty string returns 0, otherwise counts `\n` occurrences + 1. |
| `_format_file_size` | `(size_bytes: int) -> str` | Static method. Formats bytes into human-readable string. |

### 3.2 AggregationResult

**Location:** `aggregate/services/code_aggregator.py`

```python
@dataclasses.dataclass(frozen=True)
class AggregationResult:
    file_count: int      # Number of files processed
    total_lines: int     # Total lines across all files
    output_size: int     # Output file size in bytes
```

---

## 4. Data Model

### 4.1 Class Diagram

![Class Diagram](diagrams/class_diagram.png)

---

## 5. Key Workflows

### 5.1 Aggregation Sequence

![Sequence: Aggregation](diagrams/sequence_aggregation.png)

**Step-by-step:**

1. Create output directory if it doesn't exist (`os.makedirs(parent, exist_ok=True)`).
2. Open output file for writing (`open(path, 'w', encoding='utf-8')`).
3. For each file in the sorted list:
   a. Read file content (`open(f, 'r', encoding='utf-8').read()`).
   b. If `strip_comments` is enabled, call `comment_stripper.strip_comments(content, extension)`.
   c. If `strip_whitespace` is enabled, call `whitespace_stripper.strip_whitespace(content)`.
   d. Compute relative path: `os.path.relpath(file, repo_path).replace('\', '/')`.
   e. If not the first file, write a blank line separator.
   f. Write `=== FILE: {relative_path} ===\n`.
   g. Write content.
   h. If content does not end with `\n`, write `\n`.
   i. Write `=== END FILE: {relative_path} ===\n`.
   j. Accumulate line count.
4. Close output file.
5. Get output file size via `os.path.getsize(output_path)`.
6. Return `AggregationResult(file_count, total_lines, output_size)`.

### 5.2 Output Format Specification

```
=== FILE: src/app.ts ===
console.log("hello");
=== END FILE: src/app.ts ===

=== FILE: src/utils.ts ===
export function add(a, b) { return a + b; }
=== END FILE: src/utils.ts ===
```

**Rules:**
- One blank line between file entries (after `END FILE`, before next `FILE`).
- No trailing blank line after the last `END FILE`.
- If file content doesn't end with `\n`, one is appended before `END FILE`.
- Relative paths always use forward slashes (`/`), even on Windows.

### 5.3 File Size Formatting

| Range | Format | Example |
|-------|--------|---------|
| < 1024 bytes | `{n} bytes` | `512 bytes` |
| 1024 bytes to < 1 MB | `{n:.1f} KB` | `4.2 KB` |
| >= 1 MB | `{n:.1f} MB` | `1.5 MB` |

---

## 6. Security Considerations

### 6.1 UTF-8 Handling (L2-011)

All file reads and writes use explicit `encoding='utf-8'`. Files with invalid UTF-8 bytes will raise `UnicodeDecodeError`, which is caught by the handler's exception handling and results in an error log + exit code 1.

### 6.2 Directory Creation (L2-012)

Uses `os.makedirs(parent, exist_ok=True)` which is safe — it creates only missing directories and does not error if they already exist.

---

## 7. Open Questions

| ID | Question | Status |
|----|----------|--------|
| OQ-01 | Should files that fail to decode as UTF-8 be skipped (with a warning) rather than aborting the entire aggregation? | **Open:** Current design aborts. Skipping with a warning may be more user-friendly. |
| OQ-02 | Should the output file include a header with metadata (timestamp, tool version, flags used)? | **Open:** Not in current requirements. Could improve traceability of output files. |
