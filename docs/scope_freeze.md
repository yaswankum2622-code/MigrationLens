# Scope Freeze

MigrationLens is a local-first PostgreSQL migration-risk linter for application code.

The current committed scope includes deterministic scanning for:

- Python/MySQL application code with optional tree-sitter and AST fallback.
- MySQL DDL and optional live MySQL schema introspection.
- Oracle SQL snippets, MongoDB/pymongo snippets, Java/JDBC/Hibernate, Node/TypeScript Prisma/Sequelize, and C#/EF Core demo code.
- YAML rule matching, rule fixtures, risk scoring, readiness scoring, explanations, validation, blast-radius graphing, CLI, Streamlit, benchmark reports, and Markdown/JSON/SARIF export.

All external systems are optional. The default scanner must not require MySQL, PostgreSQL, Docker, Gemini, Hugging Face, GitHub tokens, Java, Node.js, or .NET.

Explicitly frozen out of default behavior:

- Required hosted deployment.
- Required live database validation.
- Required LLM calls.
- Secret storage.
- Automatic schema/data conversion.
- GitHub PR/comment bot behavior.
- Embeddings or semantic search generation.

Docker and Hugging Face material are kept as optional deployment material. The primary showcase path is local Streamlit plus generated reports, benchmark evidence, SARIF, and manually captured screenshots/GIFs.
