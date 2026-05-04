# LinkedIn Post Draft

I built MigrationLens: "Semgrep for PostgreSQL migrations."

Schema and data migration tools are necessary, but they do not find every database assumption embedded in application code. MigrationLens scans application code, detects line-level PostgreSQL migration risks, scores readiness, builds a blast-radius graph, and exports Markdown, JSON, and SARIF.

Current release includes:

- 55 deterministic YAML rules.
- Python AST scanning with optional tree-sitter metadata.
- Deterministic Oracle, MongoDB, Java, Node/TypeScript, and C# demo scanners.
- Dynamic SQL detection.
- sqlglot-backed fix validation.
- Streamlit dashboard.
- CLI and benchmark evaluator.
- SARIF output for GitHub Code Scanning workflows.

The current demo benchmarks run at 100% recall with 0% approximate false positives across the local benchmark fixtures.
