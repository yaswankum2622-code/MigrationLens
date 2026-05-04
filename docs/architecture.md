# Architecture

MigrationLens is intentionally deterministic-first.

Pipeline:

1. `repo_walker` finds supported source files under the requested code path: Python, Java, JavaScript, TypeScript, TSX, and C#.
2. `code_parser` supports parser backends: `auto`, `ast`, and optional `tree_sitter`. `auto` tries tree-sitter first and safely falls back to the Python `ast` backend if tree-sitter is unavailable or fails.
3. `text_parser` performs deterministic line-oriented extraction for Oracle, MongoDB, Java, Node/TypeScript, and C# demo paths without requiring those runtimes.
4. `dynamic_sql_tracer` flags runtime SQL construction in Python.
5. `sql_parser` uses `sqlglot` for safe SQL metadata extraction.
5. `schema.mysql_ddl_reader` optionally reads a MySQL DDL file supplied with `--schema-file`; it extracts tables, columns, indexes, constraints, views, routines, and MySQL-specific schema features without requiring a live database connection.
6. `schema.mysql_live_reader` optionally introspects a live MySQL database when `--schema-source live`, `--mysql-dsn`, or `MIGRATIONLENS_MYSQL_DSN` is used. Credentials are masked in logs and audit reports.
7. `rules.engine` loads YAML rules and creates findings. Rules can optionally specify `source_dialect` so Oracle/Mongo/language rules do not affect the MySQL/Python benchmark path.
8. `risk_scorer` normalizes risk scores and severity bands.
9. `explainer` uses deterministic rule text, with optional Gemini enhancement through `llm.gemini_client`. Gemini only improves wording and never detects or changes findings.
10. `sql_validator` validates fix templates in `sqlglot`, `postgres`, or `auto` mode. `sqlglot` is the default. `auto` tries PostgreSQL sandbox validation when `MIGRATIONLENS_POSTGRES_DSN` is configured and otherwise falls back to `sqlglot`.
11. `mapping.schema_mapper` enriches findings with touched tables, columns, routines, and mapping confidence when a schema catalog is available.
12. `blast_radius` builds a NetworkX graph, including schema object nodes for schema-aware scans.
13. `storage.postgres_store` can optionally persist redacted scan results into the `migrationlens_meta` PostgreSQL schema when `--persist` is used and `MIGRATIONLENS_POSTGRES_DSN` is configured. It can also optionally prepare a pgvector-ready schema section when `--enable-pgvector` is requested.
14. Reporters export Markdown, JSON, and SARIF, with schema summary and schema impact included when a schema file or live schema source is provided.
15. `scripts/render_pr_comment.py` renders a concise redacted PR summary from the generated scan JSON and benchmark output for GitHub workflow use.
16. Streamlit renders the same scan result used by the CLI.

The default Python extraction semantics remain AST-compatible so the benchmark stays stable across environments. Tree-sitter is optional and is not required for local scans, CI scans, or Streamlit. When available, tree-sitter provides CST traversal metadata such as node type and line spans while preserving AST-compatible touchpoints.

Schema source selection is explicit and safe by default. In `auto` mode, `--schema-file` wins over a live DSN. Use `--schema-source live` to force live introspection. If the MySQL DSN is missing or the connection fails, the scan continues and writes `mysql_live_reader_audit.md` with masked connection metadata and warnings.

Schema-to-code mapping is deterministic and best-effort. It prefers `sqlglot` table extraction, falls back to SQL regexes for `FROM`, `JOIN`, `UPDATE`, `INSERT INTO`, and `DELETE FROM`, and then matches schema column/routine names from the parsed DDL catalog.

PostgreSQL sandbox validation is optional. When enabled, it builds a temporary shadow schema from the parsed MySQL DDL catalog, maps common MySQL types onto PostgreSQL-compatible types, and uses safe `PREPARE` / `EXPLAIN` probes on `SELECT` candidates. If the DSN is missing or the sandbox cannot prove a fix, validation falls back to `NEEDS_REVIEW` instead of failing the scan.

PostgreSQL persistence is also optional. The CLI only attempts it when `--persist` is passed. If `MIGRATIONLENS_POSTGRES_DSN` is missing or the database is unavailable, the scan completes normally and records a persistence warning instead of failing.

pgvector support is storage-preparation only. When `--enable-pgvector` is used alongside `--persist`, MigrationLens attempts to create the `vector` extension and an `embeddings` table. If pgvector is unavailable, persistence still works without embeddings and the scan continues with a warning. No embeddings, semantic search, or vector retrieval are generated in the current implementation.

The scanner never scans `migrationlens_charter_v3.md` as input data. Benchmark commands scan explicit demo folders under `data/`.
