# aggregate

A CLI tool that aggregates repository source code into a single file for LLM consumption.

## Installation

```bash
pip install -e .
```

## Usage

```bash
aggregate --path /path/to/repo
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--path` | *(required)* | Root path of the repository to scan |
| `--output` | `codebase.txt` | Output file path |
| `--strip-comments` / `--no-strip-comments` | enabled | Remove comments from source files |
| `--strip-whitespace` / `--no-strip-whitespace` | enabled | Collapse unnecessary whitespace |
| `--ignore` | none | Additional folders/paths to exclude (repeatable) |

### Examples

```bash
# Aggregate a repo with defaults
aggregate --path ./my-project

# Custom output and ignore folders
aggregate --path ./my-project --output context.txt --ignore node_modules dist

# Keep comments intact
aggregate --path ./my-project --no-strip-comments
```

## Development

```bash
pip install -e ".[test]"
pytest
```

## Requirements

- Python >= 3.10
