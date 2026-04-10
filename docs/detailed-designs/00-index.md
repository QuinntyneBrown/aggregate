# Detailed Designs — Index

| # | Feature | Status | Description |
|---|---------|--------|-------------|
| 01 | [CLI Interface & Orchestration](01-cli-interface/README.md) | Draft | Argument parsing, input validation, command orchestration, error handling, and exit codes |
| 02 | [File Discovery](02-file-discovery/README.md) | Draft | Recursive file discovery with extension filtering, directory exclusions, and .gitignore support |
| 03 | [Code Aggregation](03-code-aggregation/README.md) | Draft | Reading discovered files and writing delimited output with statistics |
| 04 | [Comment Stripping](04-comment-stripping/README.md) | Draft | State-machine-based removal of C-style and HTML comments preserving string literals |
| 05 | [Whitespace Stripping](05-whitespace-stripping/README.md) | Draft | Trailing whitespace trimming and consecutive blank line collapsing |

## Traceability

| Feature | L1 Requirements | L2 Requirements |
|---------|----------------|-----------------|
| 01 - CLI Interface | L1-001, L1-006, L1-007 | L2-001, L2-002, L2-003, L2-004, L2-005, L2-017, L2-018, L2-019, L2-020, L2-022 |
| 02 - File Discovery | L1-002 | L2-006, L2-007, L2-008, L2-009, L2-020, L2-021 |
| 03 - Code Aggregation | L1-003 | L2-010, L2-011, L2-012, L2-018, L2-021 |
| 04 - Comment Stripping | L1-004 | L2-013, L2-014 |
| 05 - Whitespace Stripping | L1-005 | L2-015, L2-016 |
