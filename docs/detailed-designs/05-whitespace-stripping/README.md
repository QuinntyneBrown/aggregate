# Feature 05: Whitespace Stripping — Detailed Design

## 1. Overview

### 1.1 Purpose

The Whitespace Stripping feature collapses excessive whitespace in source file content to reduce token count for LLM consumption. It trims trailing whitespace from lines, preserves leading indentation, and collapses sequences of three or more consecutive blank lines into a single blank line.

### 1.2 Scope

This design covers:
- Trailing whitespace (spaces and tabs) trimming per line
- Leading indentation preservation
- Consecutive blank line collapsing (3+ → 1)
- Line ending detection and preservation (CRLF vs LF)

### 1.3 Requirements Traceability

| Requirement | Summary |
|-------------|---------|
| L1-005 | Whitespace Stripping |
| L2-015 | Trailing whitespace trimming, blank line collapsing |
| L2-016 | Line ending preservation |

---

## 2. Architecture

### 2.1 C4 Component Diagram

![C4 Component](diagrams/c4_component.png)

The `WhitespaceStripper` is called by `CodeAggregatorService` during the aggregation loop, once per file when whitespace stripping is enabled. It has no external dependencies.

---

## 3. Component Details

### 3.1 WhitespaceStripper

**Location:** `aggregate/services/whitespace_stripper.py`

**Responsibility:** Given file content as a string, normalize whitespace according to the rules defined in L2-015 and L2-016, and return the processed string.

**Methods:**

| Method | Signature | Description |
|--------|-----------|-------------|
| `strip_whitespace` | `(content: str) -> str` | Main entry point. Detects line endings, processes lines, and returns result. |
| `_trim_trailing` | `(line: str) -> str` | Removes trailing spaces and tabs from a single line, preserving leading indentation. |
| `_detect_line_ending` | `(content: str) -> str` | Returns `"\r\n"` if the content contains CRLF, otherwise `"\n"`. |

**No external dependencies.** This feature uses only Python standard library string operations.

---

## 4. Data Model

### 4.1 Class Diagram

![Class Diagram](diagrams/class_diagram.png)

---

## 5. Key Workflows

### 5.1 Whitespace Stripping Sequence

![Sequence: Stripping](diagrams/sequence_stripping.png)

**Algorithm:**

1. **Detect line ending:** Check if `\r\n` is present in content. Set `line_ending` to `"\r\n"` or `"\n"`.
2. **Normalize:** Replace all `\r\n` with `\n` for uniform processing.
3. **Split:** Split on `\n` into lines array.
4. **Process lines:** For each line:
   a. Trim trailing spaces and tabs (`rstrip(' \t')`), preserving leading indentation.
   b. Track consecutive blank line count.
5. **Collapse blank lines:** Use a counter:
   - When a blank line is encountered, increment counter. Emit a newline only for counts 1 and 2.
   - When a non-blank line follows 3+ blank lines, remove the extra emitted newline (count 2) so exactly 1 blank line remains.
   - When a non-blank line follows 1-2 blank lines, keep them as-is.
6. **Reassemble:** Join processed lines with the detected `line_ending`.
7. **Return** the processed string.

### 5.2 Blank Line Collapsing — Detailed Logic

Given input with 5 blank lines between two code lines:

```
line A
                    ← blank 1 (count=1, emit)
                    ← blank 2 (count=2, emit)
                    ← blank 3 (count=3, skip)
                    ← blank 4 (count=4, skip)
                    ← blank 5 (count=5, skip)
line B
```

When `line B` is reached with `consecutive_blank_count >= 3`:
- The buffer contains: `line A\n\n` (two newlines = one blank line + one separator)
- Remove the last `\n` → `line A\n` (one newline = just the line ending)
- Then emit `\nline B` (separator + content = one blank line between A and B)

**Result:** `line A\n\nline B` — exactly one blank line separating the two code lines.

---

## 6. Edge Cases

| Edge Case | Behavior |
|-----------|----------|
| Empty string input | Return empty string unchanged. |
| Content with only blank lines | All blanks collapsed. Result is empty or minimal whitespace. |
| Single line, no newline | Trailing whitespace trimmed, returned as-is. |
| Mixed CRLF and LF | Presence of any `\r\n` triggers CRLF mode for the entire file. |
| Tab-only lines | Treated as blank (tabs are trailing whitespace on an otherwise empty line). |
| Lines with only leading indent + trailing whitespace | Leading indent preserved, trailing whitespace removed. |

---

## 7. Open Questions

| ID | Question | Status |
|----|----------|--------|
| OQ-01 | Should the collapsing threshold be configurable (e.g., `--max-blank-lines N`)? | **Open:** Not in current requirements. Hardcoded to collapse 3+ into 1. |
| OQ-02 | Should mixed line endings (some CRLF, some LF in same file) be normalized entirely to one style? | **Resolved:** Yes — the dominant style is detected and applied uniformly. If `\r\n` appears anywhere, CRLF is used throughout. |
