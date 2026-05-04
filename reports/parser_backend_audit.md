# Parser Backend Audit

## Summary

- Code path: `data/demo_sakila/app`
- Python files scanned: 6
- Available Python backends: `ast`, `auto`, `tree_sitter`
- Default CLI backend mode: `auto`
- AST touchpoint count: 22 code-parser touchpoints
- Tree-sitter touchpoint count: 22 code-parser touchpoints when installed
- Dynamic SQL tracer touchpoints in Sakila scan: 4
- Latest Sakila scan touchpoints: 26
- Latest Sakila scan findings: 37
- Benchmark recall: 100.0%
- Benchmark false-positive percentage: 0.0%

## Backend Behavior

`parse_python_file(path, backend="auto")` attempts the optional tree-sitter backend first. If tree-sitter is unavailable or parsing fails, it falls back to `AstCodeParser` and marks touchpoints with `parser_fallback_used: true`.

Tree-sitter extraction now performs CST traversal for relevant nodes and adds metadata such as:

- `cst_extraction_enabled`
- `cst_nodes_seen`
- `cst_node_type`
- `start_line`
- `end_line`
- `node_type`

The emitted touchpoints remain AST-compatible to preserve benchmark parity.

## Text Parser Coverage

`migrationlens/parsing/text_parser.py` handles deterministic line-oriented extraction for:

- Oracle SQL snippets
- MongoDB/pymongo snippets
- Java/JDBC/Hibernate snippets
- Node/TypeScript Prisma/Sequelize snippets
- C#/EF Core snippets

These touchpoints are tagged with `source_dialect` so dialect-specific rules do not alter the Sakila MySQL/Python baseline.

