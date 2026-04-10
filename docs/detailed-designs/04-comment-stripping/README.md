# Feature 04: Comment Stripping — Detailed Design

## 1. Overview

### 1.1 Purpose

The Comment Stripping feature removes comments from source file content before it is written to the aggregated output. This reduces token count when the output is consumed by LLMs, where comments add noise without contributing to understanding code structure.

### 1.2 Scope

This design covers:
- C-style single-line comment removal (`//`) for `.cs`, `.ts`, `.js`, `.scss`, `.css`
- C-style multi-line comment removal (`/* */`) for the same extensions
- HTML comment removal (`<!-- -->`) for `.html`
- String literal preservation (comments inside strings must not be removed)
- Template literal support for `.ts` and `.js`
- Passthrough for unsupported file types (`.json`, `.yaml`, `.yml`, `.csproj`, `.sln`)

### 1.3 Requirements Traceability

| Requirement | Summary |
|-------------|---------|
| L1-004 | Comment Stripping |
| L2-013 | C-style comment removal with string literal preservation |
| L2-014 | HTML comment removal |

---

## 2. Architecture

### 2.1 C4 Component Diagram

![C4 Component](diagrams/c4_component.png)

The `CommentStripper` is called by `CodeAggregatorService` during the aggregation loop, once per file when comment stripping is enabled.

---

## 3. Component Details

### 3.1 CommentStripper

**Location:** `aggregate/services/comment_stripper.py`

**Responsibility:** Given file content and a file extension, remove comments while preserving string literals. Return content unchanged for unsupported file types.

**Class constants:**

| Constant | Type | Value |
|----------|------|-------|
| `C_STYLE_EXTENSIONS` | `frozenset[str]` | `{".cs", ".ts", ".js", ".scss", ".css"}` |

**Methods:**

| Method | Signature | Description |
|--------|-----------|-------------|
| `strip_comments` | `(content: str, file_extension: str) -> str` | Main entry point. Dispatches to the appropriate stripping method based on extension. |
| `_strip_c_style_comments` | `(content: str, supports_template_literals: bool) -> str` | Character-by-character state machine for C-style comment removal. |
| `_strip_html_comments` | `(content: str) -> str` | Removes `<!-- -->` blocks from HTML content. |
| `_emit_string_literal` | `(content: str, start: int, quote_char: str, output: list[str]) -> int` | Emits a complete string literal to the output buffer, handling escape sequences. Returns the index after the closing quote. |

**Dispatch logic:**

```python
def strip_comments(self, content: str, file_extension: str) -> str:
    ext = file_extension.lower()
    if ext in self.C_STYLE_EXTENSIONS:
        supports_templates = ext in (".ts", ".js")
        return self._strip_c_style_comments(content, supports_templates)
    elif ext == ".html":
        return self._strip_html_comments(content)
    else:
        return content  # passthrough
```

---

## 4. Data Model

### 4.1 Class Diagram

![Class Diagram](diagrams/class_diagram.png)

---

## 5. Key Workflows

### 5.1 C-Style Comment Stripping (State Machine)

![Sequence: C-Style](diagrams/sequence_c_style.png)

The algorithm processes the content character by character using index `i`:

**States (implicit, determined by current character pair):**

1. **String literal** — When `"`, `'`, or `` ` `` (backtick for `.ts`/`.js` only) is encountered:
   - Call `_emit_string_literal()` which copies characters until the matching closing quote.
   - Handles `\` escape sequences (emits both `\` and the next character).
   - For non-backtick strings, `\n` terminates the literal (malformed input guard).
   - Returns the index after the closing quote.

2. **Single-line comment `//`** — When `/` followed by `/`:
   - Advance index past `//`.
   - Skip characters until `\n` is reached (don't consume the `\n`).

3. **Multi-line comment `/* */`** — When `/` followed by `*`:
   - Advance index past `/*`.
   - Skip characters until `*/` is found.
   - Advance index past `*/`.

4. **Normal character** — Append to output buffer, advance index.

**Output:** Uses a `list[str]` as a buffer, joined with `''.join()` at the end.

### 5.2 HTML Comment Stripping

![Sequence: HTML](diagrams/sequence_html.png)

Simpler character scan:

1. Check for `<!--` (4-character sequence).
2. If found, advance past it and skip until `-->` is found.
3. Otherwise, emit the current character.

---

## 6. Edge Cases

| Edge Case | Behavior |
|-----------|----------|
| `"// not a comment"` in `.ts` | String literal preserved — `//` inside quotes is not a comment. |
| `` `/* template ${expr} */` `` in `.ts` | Template literal preserved — `/* */` inside backticks is not a comment. |
| Nested `/* /* inner */ */` | Only the first `*/` closes the comment. The outer `*/` appears as normal text. This matches standard C behavior. |
| Unclosed `/*` at end of file | Everything from `/*` to EOF is consumed (treated as comment). |
| Unclosed string literal | Everything from the opening quote to EOF is emitted as-is. |
| `//` inside `/* block */` | Ignored — already inside a block comment. |
| `.json` file with `//` | Content returned unchanged — JSON is not in `C_STYLE_EXTENSIONS`. |

---

## 7. Open Questions

| ID | Question | Status |
|----|----------|--------|
| OQ-01 | Should SCSS/CSS `//` comments be handled differently? SCSS supports `//` but standard CSS does not. | **Resolved:** Treat both the same — strip `//` from both. The `.scss` extension implies SASS preprocessing where `//` is valid. Standard `.css` files rarely contain `//` comments. |
| OQ-02 | Should Python-style `#` comments be supported if `.py` is added to supported extensions in the future? | **Open:** Not needed now. Can be added as a new stripping mode if Python files are supported later. |
