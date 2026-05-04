# MigrationLens Current State Audit

Generated for the current repository state after the deterministic multi-dialect scanner pass.

## Project Status Summary

- Status: release-ready local/static-analysis project with optional external integrations.
- Primary showcase path: local Streamlit dashboard, screenshots/GIFs, GitHub repository, generated reports, benchmark evidence, and SARIF export.
- Hugging Face hosted deployment: optional deployment material only, not a completion blocker.
- Default scan behavior: unchanged for Sakila MySQL/Python demo.

## Baseline Metrics

- Tests: 138 passed, 3 skipped in latest full local run.
- Rule catalog: 55 YAML rules.
- Rule fixtures: 110/110 passing.
- Sakila CLI findings: 37.
- Sakila readiness score: 15.4.
- Sakila benchmark: PASS, recall 100.0%, approximate false-positive rate 0.0%.
- Security release gate: PASS, REAL_SECRET 0, NEEDS_REVIEW 0.
- Streamlit startup smoke check: PASS.

## Implemented Modules

- Python scanner: `migrationlens/parsing/code_parser.py`, `migrationlens/parsing/dynamic_sql_tracer.py`
- Optional tree-sitter backend with AST fallback: `migrationlens/parsing/code_parser.py`, `migrationlens/parsing/tree_sitter_queries.py`
- Deterministic text scanners: `migrationlens/parsing/text_parser.py`
- SQL parser: `migrationlens/parsing/sql_parser.py`
- MySQL DDL reader: `migrationlens/schema/mysql_ddl_reader.py`
- Live MySQL reader: `migrationlens/schema/mysql_live_reader.py`
- Schema-to-code mapper: `migrationlens/mapping/schema_mapper.py`
- Rule engine and fixtures: `migrationlens/rules/engine.py`, `migrationlens/rules/fixtures.py`
- Scoring/readiness: `migrationlens/scoring/`
- Blast-radius graph: `migrationlens/graph/blast_radius.py`
- Validation: `migrationlens/validation/sql_validator.py`
- Structured Gemini wrapper: `migrationlens/llm/gemini_client.py`
- Security redactor/release gate: `migrationlens/security/redactor.py`
- Reports: `migrationlens/reporting/`
- Optional PostgreSQL persistence and pgvector-ready schema: `migrationlens/storage/`
- CLI: `migrationlens/cli.py`
- Streamlit dashboard: `migrationlens/ui/dashboard.py`

## Current Demo And Benchmark Status

| Demo | Expected | Actual | Recall | False Positive | Status |
|---|---:|---:|---:|---:|---|
| Sakila MySQL/Python | 37 | 37 | 100.0% | 0.0% | PASS |
| Oracle HR deterministic SQL | 13 | 13 | 100.0% | 0.0% | PASS |
| MongoDB mflix deterministic pymongo | 13 | 13 | 100.0% | 0.0% | PASS |
| Java/JDBC/Hibernate | 12 | 12 | 100.0% | 0.0% | PASS |
| Node/TypeScript Prisma/Sequelize | 11 | 11 | 100.0% | 0.0% | PASS |
| C#/EF Core | 10 | 10 | 100.0% | 0.0% | PASS |

## Documentation Status

- README: updated for deterministic multi-dialect demos and optional deployment.
- Architecture: `docs/architecture.md`
- Security: `docs/security.md`
- Rule authoring: `docs/rule_authoring.md`
- SARIF integration: `docs/sarif_integration.md`
- Deployment/release/showcase docs: `docs/deployment.md`, `docs/public_release_guide.md`, `docs/showcase_guide.md`, `docs/release_checklist.md`, `docs/screenshot_checklist.md`

## Deployment Status

- GitHub packaging: ready.
- GitHub Actions: configured for pytest, security release gate, rule fixtures, schema-aware scan, benchmark, artifacts, SARIF upload, and workflow-based PR comment rendering.
- Local Streamlit showcase: ready.
- Dockerfile: present for optional container/Space deployment.
- Hugging Face: optional deployment material, not required.

## Remaining Master-Spec Gaps

| Gap | Classification | Status | Exact Next Action |
|---|---|---|---|
| Live Postgres PREPARE/EXPLAIN proof against a configured DSN | OPTIONAL_PENDING_LOCAL_DSN | PARTIAL | Run validation with `MIGRATIONLENS_POSTGRES_DSN` in a real PostgreSQL instance and commit only masked audit evidence. |
| External GitHub Actions green proof after push | MANUAL_AFTER_PUSH | NOT COMPLETE | Push the repository and confirm hosted `CI` and `PR Comment` workflows complete successfully. |
| Screenshots/GIF assets | FINAL_MANUAL_SHOWCASE_STEP | NOT COMPLETE | Manually capture dashboard/report screenshots after final verification. |
