# Repository File Inventory

## Keep Categories

| Path | Classification | Reason |
|---|---|---|
| `migrationlens/` | KEEP_SOURCE | Core scanner, rules, schema, mapping, validation, security, storage, CLI, and UI source |
| `migrationlens/rules/catalog/` | KEEP_SOURCE | 55 YAML rules with fixtures |
| `tests/` | KEEP_TEST | 131 passing tests, 3 optional integration skips |
| `data/demo_sakila/` | KEEP_DEMO_DATA | Primary MySQL/Python demo and schema |
| `data/demo_oracle_preview/` | KEEP_DEMO_DATA | Deterministic Oracle SQL demo |
| `data/demo_mflix_preview/` | KEEP_DEMO_DATA | Deterministic MongoDB/pymongo demo |
| `data/demo_java_app/` | KEEP_DEMO_DATA | Java/JDBC/Hibernate demo |
| `data/demo_node_app/` | KEEP_DEMO_DATA | Node/TypeScript Prisma/Sequelize demo |
| `data/demo_csharp_app/` | KEEP_DEMO_DATA | C#/EF Core demo |
| `data/benchmark/` | KEEP_DEMO_DATA | Benchmark ground truth files |
| `docs/` | KEEP_DOC | Architecture, security, release, showcase, SARIF, and authoring documentation |
| `README.md` | KEEP_DOC | Public project entrypoint |
| `LICENSE` | KEEP_DOC | MIT license |
| `Dockerfile` | KEEP_DOC | Optional Docker/Hugging Face deployment material |
| `.github/workflows/ci.yml` | KEEP_SOURCE | CI, benchmark, security gate, SARIF upload workflow |
| `assets/architecture.mmd` | KEEP_ASSET | Mermaid architecture source |
| `assets/sarif-2.1.0-schema.json` | KEEP_ASSET | SARIF validation schema for tests |
| `reports/benchmark_latest.md` | KEEP_SAMPLE_REPORT | Current MySQL benchmark evidence |
| `reports/oracle_benchmark_latest.md` | KEEP_SAMPLE_REPORT | Oracle benchmark evidence |
| `reports/mongo_benchmark_latest.md` | KEEP_SAMPLE_REPORT | MongoDB benchmark evidence |
| `reports/java_benchmark_latest.md` | KEEP_SAMPLE_REPORT | Java benchmark evidence |
| `reports/node_benchmark_latest.md` | KEEP_SAMPLE_REPORT | Node/TypeScript benchmark evidence |
| `reports/csharp_benchmark_latest.md` | KEEP_SAMPLE_REPORT | C# benchmark evidence |
| `reports/security_redaction_audit.md` | KEEP_SAMPLE_REPORT | Security release gate evidence |
| `reports/rule_fixture_results.md` | KEEP_SAMPLE_REPORT | Rule fixture evidence |
| `reports/full_charter_completion_audit.md` | KEEP_SAMPLE_REPORT | Current charter status |
| `reports/current_state_audit.md` | KEEP_SAMPLE_REPORT | Current repo status |
| `reports/repo_file_inventory.md` | KEEP_SAMPLE_REPORT | This inventory |

## Generated But Useful

| Path | Classification | Reason |
|---|---|---|
| `reports/migrationlens_report.md` | GENERATED_BUT_USEFUL | Latest Markdown report |
| `reports/migrationlens_findings.json` | GENERATED_BUT_USEFUL | Latest JSON report |
| `reports/migrationlens.sarif` | GENERATED_BUT_USEFUL | Latest SARIF report |
| `reports/schema_reader_audit.md` | GENERATED_BUT_USEFUL | Schema reader evidence |
| `reports/schema_mapping_audit.md` | GENERATED_BUT_USEFUL | Schema impact evidence |
| `reports/postgres_validation_audit.md` | GENERATED_BUT_USEFUL | Validation evidence |
| `reports/mysql_live_reader_audit.md` | GENERATED_BUT_USEFUL | Optional live reader evidence |
| `reports/parser_backend_audit.md` | GENERATED_BUT_USEFUL | Parser backend evidence |
| `reports/storage_audit.md` | GENERATED_BUT_USEFUL | Optional persistence evidence |
| `reports/pgvector_audit.md` | GENERATED_BUT_USEFUL | Optional pgvector-ready schema evidence |

## Safe To Delete Locally

| Pattern | Classification | Reason |
|---|---|---|
| `__pycache__/` | SAFE_TO_DELETE | Python bytecode cache |
| `.pytest_cache/` | SAFE_TO_DELETE | Local pytest cache |
| `*.log` | SAFE_TO_DELETE | Local logs |
| `reports/*_check/` | SAFE_TO_DELETE | Local temporary verification outputs |
| `reports/validation_auto/` | SAFE_TO_DELETE | Local temporary validation output |
| `reports/storage_check/` | SAFE_TO_DELETE | Local temporary persistence output |
| `reports/pgvector_check/` | SAFE_TO_DELETE | Local temporary pgvector output |
| `reports/mysql_live_missing_dsn/` | SAFE_TO_DELETE | Local temporary live-reader output |

No cleanup was required for source, tests, rules, demo data, docs, CI, or important sample reports.

