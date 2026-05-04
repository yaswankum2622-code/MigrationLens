# MigrationLens — Project Charter (v3.0, Final)

> *Senior-engineer rewrite. Developer-first positioning. Blast-radius graph, YAML rule catalog, validated fixes, SARIF output, dynamic SQL tracing, ORM-aware analysis, migration readiness scoring.*

---

## 1. Project Name

**MigrationLens** — A PostgreSQL Migration-Risk Linter for Application Code

---

## 2. One-line Tagline

> *Semgrep for PostgreSQL migrations.* An open-source linter that scans application code and source schemas to surface PostgreSQL migration risks at the line of code — with validated fixes, blast-radius graphs, and GitHub Code Scanning integration.

---

## 3. Executive Summary

MigrationLens is an open-source, developer-first PostgreSQL migration-risk linter for application code. It combines AST-based code analysis (tree-sitter), SQL dialect parsing (sqlglot), schema-aware risk mapping, a versioned YAML rule catalog, validated PostgreSQL fix suggestions, blast-radius graphs that trace risk from file → function → query → table → column, and engineering-ready outputs in markdown, JSON, and SARIF formats.

The tool is positioned as a **lint pass for migrations**: it runs locally during development, in CI/CD as a pre-cutover check, or inside GitHub Code Scanning where findings appear next to other security and quality issues. Detection is deterministic — rule engines and parsers do the work — and an LLM is used only as an assistant for explanation and fix proposal. Every LLM-suggested fix is then validated by sqlglot parsing and (where possible) `PREPARE` / `EXPLAIN` execution against a temporary PostgreSQL container, producing a confidence badge per fix.

MigrationLens is complementary to existing migration ecosystem players. AWS SCT, Ora2Pg, pgloader, EDB Migration Toolkit, and MongoDB Relational Migrator convert *schemas and data*. CAST Highlight and Azure Migrate analyze *infrastructure*. MigrationLens occupies the underserved middle: **the application code that calls the database**, where the documented majority of post-cutover failures originate.

The MVP targets MySQL → PostgreSQL with Python applications and ships with three pre-loaded demos, a benchmark dataset, a 25+ rule catalog, blast-radius visualization, validated fix suggestions, and SARIF export. Subsequent versions extend coverage to Oracle, MongoDB, multi-language scanning, and full GitHub PR integration.

---

## 4. Problem Statement

Database migrations to PostgreSQL fail at high rates. Industry research from Gartner indicates roughly 83% of data migration projects exceed budget or timeline; NetApp data suggests only 16% finish on time and within budget. The headline numbers vary by source, but the underlying pattern is consistent: **the cause of most failures is not migration mechanics — it is undiscovered application-level dependencies that surface only after cutover**.

The migration workflow today:

1. Schema converted with Ora2Pg / AWS SCT / pgloader.
2. Data migrated with AWS DMS / native dump-restore.
3. Application pointed at the new PostgreSQL instance.
4. Production breaks because some part of the application — a raw SQL string, an ORM model, a stored procedure call, a JSON query, a pagination clause — uses syntax that does not exist or behaves differently in PostgreSQL.

The list of dialect traps is well-known: Oracle's `CONNECT BY` and `ROWNUM`, MySQL's `LIMIT offset, count` and backtick identifiers, MongoDB's `$elemMatch` on nested arrays, MySQL's `JSON_EXTRACT` versus PostgreSQL's `->>`. Each issue is individually solvable; the problem is *finding* them across a codebase of tens of thousands of files before cutover.

The current options for finding these issues:

| Approach | Limitation |
|---|---|
| Manual `grep` and code review | Misses dynamic SQL, ORM-generated SQL, and patterns spread across files |
| Migration consultancy | ₹50L–₹2Cr per engagement; out of reach for startups and mid-size firms |
| Migrate and fix what breaks in production | The implicit default; explains the failure rates |

There is no widely adopted open-source tool that performs **application-code-level PostgreSQL migration risk linting** with a versioned rule catalog, validated fixes, and CI-ready output. This is the gap MigrationLens addresses.

---

## 5. Why This Matters Now

PostgreSQL adoption has accelerated for compounding reasons.

**Cost.** Oracle and SQL Server licensing represents a major controllable line item in many enterprise IT budgets. PostgreSQL is free under a permissive license.

**Cloud parity.** Every major cloud provider offers managed PostgreSQL: AWS RDS / Aurora, Google Cloud SQL / AlloyDB, Azure Database for PostgreSQL.

**Capability.** JSONB, the extension ecosystem (PostGIS, TimescaleDB, pgvector), procedural language flexibility, and full-text search cover use cases that previously required Oracle's enterprise features.

**AI alignment.** pgvector is now the most common path to adding vector search to existing PostgreSQL deployments. Migration to PostgreSQL has become a *prerequisite* for many AI initiatives.

**Modernization pressure.** Decade-old database stacks with embedded business logic in stored procedures and undocumented application dependencies are facing migration mandates.

The intersection of these forces produces a high volume of in-flight PostgreSQL migration projects, each carrying the unaddressed application-level risk this tool surfaces.

---

## 6. Target Users

**Primary**
- Backend and data engineers running MySQL/Oracle/MongoDB → PostgreSQL migrations
- Tech leads and engineering managers needing pre-cutover risk visibility
- Solution architects at services firms (TCS, Infosys, Persistent, Capgemini, MigOps)
- Developers at startups consolidating on PostgreSQL with pgvector for AI workloads

**Secondary**
- DBAs preparing migration runbooks
- DevOps engineers integrating migration risk checks into CI/CD pipelines
- Technical due-diligence teams evaluating acquisition target codebases

**Non-users**
- End users of the migrated application (not the audience)
- DBAs looking for runtime monitoring (out of scope; Xata Agent / postgres-ai serve this)

---

## 7. Core Positioning

**MigrationLens is an open-source PostgreSQL migration-risk linter for application code.**

It combines AST-based code analysis, SQL dialect parsing, schema-aware risk mapping, a YAML rule catalog, blast-radius graphs, validated PostgreSQL fix suggestions, and GitHub/SARIF-ready reports. Unlike schema/data migration tools, MigrationLens focuses on **what breaks inside the application before cutover**.

The mental model: *if Semgrep is the linter for code security, MigrationLens is the linter for PostgreSQL migration risk*.

Three commitments hold up under technical review:

- **Application-code focus, not schema or infrastructure.** The gap left by AWS SCT, Ora2Pg, pgloader, CAST Highlight, and Azure Migrate.
- **Deterministic-first, LLM-assisted, validated.** Rule engines detect; LLM explains and proposes fixes; sqlglot and a Postgres sandbox validate every fix before presenting it.
- **Engineering-ready and CI-native.** Findings export as markdown, JSON, and SARIF — the format GitHub Code Scanning consumes natively.

---

## 8. What MigrationLens Does

Six activities, each grounded in deterministic analysis with LLM assistance layered on top:

**Code analysis.** Walks an application repository, parses Python source files using tree-sitter, identifies every database touchpoint: raw SQL strings, SQLAlchemy `text()` calls, ORM model definitions, parameterized query builders, stored procedure invocations, and runtime-constructed queries.

**Schema analysis.** Reads source schema either through live connection (MySQL, MongoDB) or uploaded DDL dumps (Oracle, SQL Server, MySQL). Builds a structured representation of tables, columns, types, constraints, indexes, views, triggers, and stored procedures.

**Risk classification via rule catalog.** A versioned, YAML-defined ruleset evaluates each touchpoint. Each rule carries metadata, a detection pattern, severity, category, and a PostgreSQL fix template. The catalog is community-contributable and rule-authoring is documented.

**Blast-radius mapping.** Builds a directed graph linking each finding from file → function → query → table → column → risk → fix. The graph is queryable, visualizable, and the basis for impact analysis ("if I change `customer.profile`, what code is affected?").

**Fix suggestion and validation.** For each non-SAFE finding, the LLM proposes a PostgreSQL-compatible fix. The fix is then parsed by sqlglot to verify syntactic compatibility, and where possible executed via `PREPARE` or `EXPLAIN` against a temporary PostgreSQL container. Each fix carries a confidence badge: `VALIDATED` / `NEEDS_REVIEW` / `FAILED_VALIDATION`.

**Reporting.** Findings export as Streamlit dashboard, markdown report, JSON, and SARIF. The Migration Readiness Score (§20) is computed at the repository level so engineering managers get a single number to track.

---

## 9. What MigrationLens Does Not Do

Firm scope boundaries:

- **Does not execute the migration.** Schema conversion and data movement remain the domain of Ora2Pg, AWS SCT, pgloader, AWS DMS.
- **Does not auto-modify user code.** Suggestions are presented; the engineer applies them.
- **Does not replace human review.** LLM-generated and even validated fixes still require engineering judgment.
- **Does not connect to live Oracle / SQL Server in MVP.** DDL upload covers the realistic case.
- **Does not analyze Java / Node / .NET / Go / Ruby in MVP.** Python only; multi-language is V4.
- **Does not perform real-time monitoring.** Single-shot scan in MVP; CI integration in V4.
- **Does not provide multi-tenant SaaS, RBAC, or enterprise hosting.**
- **Does not estimate migration effort or cost.** migVisor handles this; MigrationLens stays focused on risk detection.

---

## 10. Competitive Landscape

| Tool | Schema conv. | Data migration | App-code SQL analysis | Line-level risk | LLM explanation | PG-specific fixes | Open source | Dashboard | Report export | Rule catalog | Blast-radius graph | Fix validation | SARIF/CI |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **AWS SCT** | Yes | No (pairs DMS) | Partial | Limited | No | Yes | No (free, not OSS) | Desktop UI | PDF | No | No | No | No |
| **Ora2Pg** | Yes | Yes | No | No | No | Partial | Yes | No | Text | No | No | No | No |
| **pgloader** | Yes | Yes | No | No | No | No | Yes | No | Logs | No | No | No | No |
| **EDB Migration Toolkit** | Yes | Yes | No | No | No | Partial | No (commercial) | No | Logs | No | No | No | No |
| **MongoDB Relational Migrator** | Yes | Yes | No | No | No | Partial | No (free, not OSS) | Yes | Reports | No | No | No | No |
| **CAST Highlight** | No | No | Partial | No | Limited | No | No (commercial) | Yes | Yes | Closed | No | No | No |
| **Azure Migrate** | Limited | Limited | No | No | No | No | No (Azure-only) | Yes | Reports | No | No | No | No |
| **Manual grep / code review** | No | No | Yes (manual) | Yes (manual) | No | No | N/A | No | No | No | No | No | No |
| **Consulting assessment** | Varies | Varies | Yes (manual) | Yes | No | Yes | No | Varies | Yes | Internal | No | Manual | No |
| **MigrationLens** | No (delegated) | No (delegated) | **Yes** | **Yes** | **Yes** | **Yes (validated)** | **Yes (MIT)** | **Yes (Streamlit)** | **MD/JSON/SARIF** | **Yes (YAML, versioned)** | **Yes** | **Yes (sqlglot + Postgres sandbox)** | **Yes** |

**Reading the table.** Mature tools handle schema and data migration well — that work is *not* what MigrationLens duplicates. The four rightmost columns (rule catalog, blast-radius graph, validated fixes, SARIF/CI) are where MigrationLens occupies space no existing tool covers.

---

## 11. Defensible Differentiation

Three differentiators hold up under technical review:

**1. Linter-style developer workflow.** Existing migration tools are batch processes producing reports. MigrationLens runs the way developers expect modern code-quality tooling to run: locally in seconds, in CI as a check, in GitHub Code Scanning as inline annotations. SARIF is the lingua franca; MigrationLens speaks it natively.

**2. Deterministic + validated, not just LLM.** Detection is rule-based and parser-grounded. Fixes are LLM-proposed but parser-validated and sandbox-verified. A finding without an LLM is still a finding. A fix without validation is never presented as `VALIDATED`. This is a meaningfully different posture from LLM-only migration tools that hallucinate fixes for code they did not parse correctly.

**3. Application-code-first, schema-aware.** The blast-radius graph (§17) traces every finding from the line of code through the function, the SQL, the table, the column, and back to a fix. No existing open-source tool builds this graph for migration risk specifically.

**What this is not.** MigrationLens does not claim to replace AWS SCT, Ora2Pg, or any existing tool. It is a complementary, narrower-scope, open-source addition to the migration toolchain.

---

## 12. Why This Is 9.5/10 Unique

The base concept — "AI-assisted migration risk analyzer" — is at roughly 8.8/10 uniqueness against the open-source landscape. The seven additions below close that gap to 9.5/10:

| # | Differentiator | Why it adds uniqueness |
|---|---|---|
| 1 | **Migration Blast Radius Graph** | No open-source tool builds a file→function→query→table→column dependency graph specifically for migration risk |
| 2 | **YAML Rule Catalog** | Brings the Semgrep/ESLint pattern (versioned, testable, community-contributable rules) to PostgreSQL migration for the first time |
| 3 | **SQL Fix Validation Layer** | LLM tools propose fixes; this validates them via sqlglot parse + `PREPARE` / `EXPLAIN` in a Postgres sandbox |
| 4 | **SARIF Output / GitHub Code Scanning** | Findings appear inside GitHub's native security tab — no other migration tool does this |
| 5 | **Dynamic SQL Risk Tracing** | Flags runtime-constructed queries with low-confidence findings rather than skipping them |
| 6 | **ORM Migration Risk Module** | First-class detection of SQLAlchemy MySQL-specific patterns (`func.group_concat`, `mysql_charset`, dialect imports) |
| 7 | **Migration Readiness Score** | Repository-level severity-weighted score (0–100) for engineering managers, not just per-finding details |

What's not claimed: that any individual technique (AST parsing, sqlglot, LLM fix suggestion) is novel. What is claimed: that **the combination, packaged as a developer-first linter with the seven additions above, has not been shipped in open source**. This is verifiable via the awesome-postgresql-ai list and GitHub search.

---

## 13. MVP Scope (V1)

MVP is the smallest valuable end-to-end version with all seven differentiators present in working form.

**V1 includes:**
- Python codebase scanning via tree-sitter
- MySQL DDL upload and live connection as primary source schema input
- Raw SQL string extraction
- SQLAlchemy `text()` and ORM model detection
- ORM Migration Risk Module (SQLAlchemy MySQL patterns)
- Dynamic SQL risk tracing for string concatenation and f-strings
- Deterministic rule engine with **YAML rule catalog (initial 25+ rules)**
- Schema-to-code mapping (touchpoint linking)
- **Migration Blast Radius Graph** with file/function/query/table/column edges
- Risk scoring model (§19) and **Migration Readiness Score** (§20)
- Gemini 2.5 Flash explanation and fix-suggestion layer
- **SQL Fix Validation Layer** (sqlglot parse + Postgres sandbox `PREPARE`/`EXPLAIN`)
- Streamlit dashboard with blast-radius visualization
- Markdown, JSON, and **SARIF** export
- Three pre-loaded demo scenarios
- Benchmark dataset with `expected_findings.json`
- pytest suite ≥ 30 tests
- Docker Compose for local dev
- GitHub Actions CI with benchmark gating
- Hugging Face Spaces deployment

**V1 explicitly excludes:** Oracle, MongoDB, non-Python codebases, full PR comment integration, auto-fix application.

---

## 14. V2 / V3 / V4 Roadmap

**V2 — Oracle Source Coverage**
- Oracle DDL parsing
- Detection rules for `ROWNUM`, `CONNECT BY` / `START WITH`, `SYS_CONNECT_BY_PATH`, `MERGE INTO`, `NVL` / `NVL2`, `DECODE`, Oracle-style outer joins (`(+)`), `DUAL`, sequences
- PL/SQL package and stored procedure risk detection
- Oracle data type mapping (`NUMBER`, `VARCHAR2`, `CLOB`, `DATE` semantics)

**V3 — MongoDB and JSON Source Coverage**
- MongoDB connection and sample-based schema inference
- Detection rules for `$lookup`, `$elemMatch`, `$regex`, aggregation pipelines
- JSONB redesign suggestions (flatten vs JSONB vs split)
- Index strategy recommendations (GIN, expression indexes)

**V4 — Developer Workflow Integration**
- GitHub App with PR comment integration
- CI/CD scanning posted as PR check
- Java codebase support (tree-sitter-java + Hibernate-aware ORM module)
- Node.js / TypeScript support (tree-sitter-typescript + Sequelize/Prisma module)
- .NET / C# support (tree-sitter-c-sharp + EF Core module)
- Team-level reports across multiple repos
- Slack notifications for high-severity findings
- Confluence integration for report publishing

---

## 15. Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                      Streamlit Dashboard                            │
│  Configure → Scan → Blast Radius Graph → Findings → Reports        │
└────────────────────────────────┬───────────────────────────────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  Orchestrator (LangGraph)   │
                  └──────────────┬──────────────┘
                                 │
   ┌──────────┬──────────┬───────┼───────┬──────────┬──────────────┐
   ▼          ▼          ▼       ▼       ▼          ▼              ▼
┌─────────┐┌─────────┐┌────────┐┌──────┐┌────────┐┌──────────┐┌────────┐
│Repo     ││Code     ││SQL     ││Schema││Rule    ││Schema    ││Dynamic │
│Walker   ││Parser   ││Parser  ││Reader││Engine  ││Mapper    ││SQL     │
│         ││tree-    ││sqlglot ││MySQL ││YAML    ││links code││Tracer  │
│         ││sitter   ││        ││/DDL  ││catalog ││↔ schema  ││        │
└────┬────┘└────┬────┘└───┬────┘└──┬───┘└───┬────┘└────┬─────┘└───┬────┘
     │          │         │        │        │          │          │
     └──────────┴─────────┴────────┴────────┴──────────┴──────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  Findings Builder           │
                  │  + ORM Risk Module          │
                  └──────────────┬──────────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  Risk Scorer + Severity     │
                  └──────────────┬──────────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  LLM Explainer & Fixer      │
                  │  (Gemini 2.5 Flash, with    │
                  │   secrets redaction)        │
                  └──────────────┬──────────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  SQL Fix Validation Layer   │
                  │  ┌──────────────────────┐  │
                  │  │ 1. sqlglot parse PG  │  │
                  │  │ 2. PREPARE in sandbox│  │
                  │  │ 3. EXPLAIN if safe   │  │
                  │  │ → VALIDATED /        │  │
                  │  │   NEEDS_REVIEW /     │  │
                  │  │   FAILED_VALIDATION  │  │
                  │  └──────────────────────┘  │
                  └──────────────┬──────────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  Blast Radius Graph Builder │
                  │  (file→func→query→table→    │
                  │   column→risk→fix)          │
                  └──────────────┬──────────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  Findings Store             │
                  │  PostgreSQL + pgvector      │
                  │  (see §30 data model)       │
                  └──────────────┬──────────────┘
                                 │
                  ┌──────────────▼──────────────┐
                  │  Migration Readiness Score  │
                  │  + Report Generators        │
                  │  (Markdown / JSON / SARIF)  │
                  └─────────────────────────────┘
```

**Architectural commitments**

- Detection is deterministic. The rule engine and parsers produce findings without LLM involvement.
- The LLM operates downstream — explain + propose fixes. It does not detect.
- Every fix is parser-checked; runnable fixes are sandbox-validated.
- Findings persist in PostgreSQL with pgvector for cross-project memory.
- Local-first execution; only redacted snippets reach the LLM.

---

## 16. Core Modules

| Module | Responsibility | Key Dependencies |
|---|---|---|
| `connectors.repo_walker` | Clones / reads repo, lists Python files, respects ignores | gitpython, pathspec |
| `parsing.code_parser` | tree-sitter AST extraction; locates SQL strings, ORM models, query builders | tree-sitter, tree-sitter-python |
| `parsing.sql_parser` | sqlglot AST for extracted SQL; dialect tagging | sqlglot |
| `parsing.dynamic_sql_tracer` | Flags string-concatenated and f-string SQL with confidence scores | tree-sitter |
| `connectors.schema_reader` | MySQL DDL upload + live connection; abstract base for V2/V3 | sqlalchemy, pymysql, sqlglot |
| `rules.engine` | Loads YAML rules; evaluates against parsed code/SQL/schema | pydantic, custom rule loader |
| `rules.catalog` | YAML rule files; one rule per file; metadata, pattern, severity, fix template | YAML |
| `orm.sqlalchemy_module` | SQLAlchemy-specific MySQL pattern detection | sqlalchemy AST inspection |
| `mapping.schema_mapper` | Links each touchpoint to schema objects (table, column, stored proc) | sqlglot, sqlalchemy |
| `scoring.risk_scorer` | Per-finding risk score + severity (§19) | pydantic |
| `scoring.readiness_score` | Repository-level score (§20) | pydantic |
| `llm.gemini_client` | Gemini 2.5 Flash wrapper with structured output, retries | google-generativeai |
| `llm.explainer` | Builds prompts; returns explanation + fix proposal | langgraph, gemini_client |
| `validation.sql_validator` | sqlglot parse + Postgres `PREPARE`/`EXPLAIN` sandbox | sqlglot, psycopg2 |
| `security.redactor` | Strips secrets, connection strings, tokens from snippets before LLM calls | regex + custom rule list |
| `graph.blast_radius` | Builds the file→function→query→table→column graph | networkx |
| `storage.postgres_store` | Persists scans, findings, fix validations, embeddings, graph edges | psycopg2, pgvector |
| `reporting.markdown_report` | Markdown report generator | jinja2 |
| `reporting.html_report` | Self-contained HTML report | jinja2 |
| `reporting.sarif_exporter` | SARIF 2.1.0 export | sarif-om |
| `ui.streamlit_app` | Multi-page dashboard with blast-radius visualization | streamlit, plotly, networkx |
| `orchestrator.graph` | LangGraph state machine | langgraph |
| `cli.main` | Headless CLI entry point | click |

---

## 17. Migration Blast Radius Graph

The signature feature. The graph traces every finding through the application's structure to make impact analysis explicit.

### Graph schema

```
file (node)
  ↓ contains
function (node)
  ↓ executes
sql_query / orm_call (node)
  ↓ touches
table (node)
  ↓ accesses
column (node)
  ↓ has_finding
finding (node)
  ↓ proposes
fix (node)
```

### Worked example

```
app/routes/customer.py                          [file]
  ↓ contains
get_customer_city()                             [function]
  ↓ executes
JSON_EXTRACT(customer.profile, '$.city')        [sql_query]
  ↓ touches
customer                                        [table]
  ↓ accesses
profile                                         [column, type=JSON]
  ↓ has_finding
WILL_BREAK · Critical · score=92                [finding]
  ↓ proposes
customer.profile ->> 'city'                     [fix, status=VALIDATED]
```

### What it enables

- **Reverse impact queries** — "if I migrate the `customer.profile` column, which files have findings?" → list of affected files and functions.
- **Critical-table prioritization** — "which tables have the most WILL_BREAK findings touching them?" → tables ranked by risk concentration.
- **Function-level rollups** — "which functions have the highest risk score across all their touchpoints?" → pinpoints the riskiest code paths.
- **Dependency visualization** — the dashboard renders the graph (using Plotly + networkx) so engineers see migration impact spatially, not just as a list.

### Storage

Edges are persisted in `migrationlens_meta.blast_radius_edges` with edge type, source/target node IDs, and metadata. The graph is rebuilt on every scan and queryable via the dashboard or via SQL directly.

### Why this differentiates

No existing open-source migration tool builds this graph. Schema converters work at schema level; infrastructure dependency mappers work at network/server level. The blast-radius graph occupies the application-code layer — exactly where the documented majority of migration breakage originates.

---

## 18. PostgreSQL Migration Rule Catalog

The rule catalog is a first-class artifact of the project, modeled on Semgrep, ESLint, and SonarQube rule catalogs. Rules live as individual YAML files in `rules/catalog/`, are versioned, are unit-tested, and are open to community contribution.

### Rule format

```yaml
rule_id: MYSQL_JSON_001
name: MySQL JSON_EXTRACT incompatible with PostgreSQL
source_dialect: mysql
target_dialect: postgresql
category: JSON function mismatch
severity: critical
risk_level: WILL_BREAK
pattern: JSON_EXTRACT
detection:
  type: sql_function_call
  function_name: JSON_EXTRACT
  arity: 2
postgres_fix_template: "{column} ->> '{json_key}'"
confidence: high
references:
  - https://www.postgresql.org/docs/current/functions-json.html
  - https://dev.mysql.com/doc/refman/8.0/en/json-search-functions.html
explanation_template: |
  MySQL's JSON_EXTRACT and JSON path syntax are not directly compatible
  with PostgreSQL. PostgreSQL uses ->, ->>, #>, and #>> operators.
test_fixtures:
  - input: SELECT JSON_EXTRACT(profile, '$.city') FROM customer
    expected_finding: true
    expected_severity: critical
  - input: SELECT name FROM customer
    expected_finding: false
version: 1.0.0
added_in: v1.0
```

### Catalog properties

- **Versioned.** Each rule has its own semver. The catalog as a whole is also versioned. Scans record which catalog version produced their findings (in `migrationlens_meta.scans.rule_catalog_version`), making historical comparisons reproducible.
- **Testable.** Each rule has at least one positive and one negative test fixture in its YAML. CI runs all rule fixtures on every commit; a rule cannot be merged without passing tests.
- **Community-contributable.** `docs/rule_authoring.md` documents how to write a new rule. PRs adding rules are welcomed and reviewed against the rule template.
- **Extensible across dialects.** The same engine handles MySQL → Postgres in V1, Oracle → Postgres in V2, MongoDB → Postgres in V3. Each rule declares its `source_dialect`.
- **ORM-aware.** A subset of rules detects ORM patterns (e.g., `MYSQL_ORM_SQLA_001` for `func.group_concat` usage in SQLAlchemy). The detection type discriminator (`sql_function_call`, `orm_method_call`, `import_statement`, `dynamic_sql_pattern`) controls how the rule is matched.

### Initial MVP rule set (25+ rules)

Distribution across categories:
- SQL dialect incompatibility: 6 rules
- Unsupported function: 4 rules
- Identifier quoting: 2 rules
- Pagination syntax: 2 rules
- JSON function mismatch: 3 rules
- ORM mapping risk (SQLAlchemy): 4 rules
- Dynamic SQL risk: 2 rules
- Stored procedure risk: 2 rules
- Date/time behavior: 2 rules
- Case sensitivity: 1 rule
- Data type mismatch: 2 rules

### Why this differentiates

Migration tools today ship monolithic, closed conversion logic. The Semgrep/ESLint pattern — open YAML rules, versioned, testable, community-contributable — has not been applied to PostgreSQL migration. MigrationLens is the first to do so.

---

## 19. Risk Scoring Model

Every finding receives a 0–100 risk score from four weighted components:

```
Risk Score = (Dialect Incompatibility × 0.40)
           + (Schema Dependency      × 0.25)
           + (Runtime Criticality    × 0.20)
           + (Confidence             × 0.15)
```

| Component | Range | What it measures |
|---|---|---|
| Dialect Incompatibility | 0–100 | How fundamentally the source pattern differs from PostgreSQL. `JSON_EXTRACT` → 95, `LIMIT 10` → 0, `MERGE INTO` → 90. Defined per rule. |
| Schema Dependency | 0–100 | Whether the touchpoint depends on schema objects with their own migration risk (stored procs, triggers, Oracle-specific types). |
| Runtime Criticality | 0–100 | Heuristic from code location: `routes/`, `views/`, `api/` → high; `tests/`, `scripts/` → low. Configurable. |
| Confidence | 0–100 | How certain the rule is. Static SQL string → 100; dynamic SQL via concatenation → 40. |

### Severity bands

| Score | Risk Level | Severity Label |
|---|---|---|
| 0–30 | SAFE | Low |
| 31–50 | MIGHT_BREAK | Medium |
| 51–65 | MIGHT_BREAK | High |
| 66–100 | WILL_BREAK | Critical |

### Calibration

The benchmark dataset (§28) validates that scoring produces sensible distributions. MVP target: ≥90% of seeded WILL_BREAK patterns score above 65; ≥85% of seeded SAFE patterns score below 30.

---

## 20. Migration Readiness Score

A repository-level score that summarizes a scan in a single number, oriented toward engineering managers and tech leads who need a status indicator without reading every finding.

### Example output

```
═══════════════════════════════════════════════════
  Migration Readiness Score: 72/100
  Status: MODERATE MIGRATION RISK
═══════════════════════════════════════════════════

  Critical findings:               8
  High findings:                  14
  Dynamic SQL risks:              11
  Stored procedure dependencies:   3
  Validated fixes available:      16
  Manual review required:          9
  Files affected:                 22 / 134
  Critical tables touched:         5

  Top 3 risk areas:
  1. app/routes/customer.py     (4 critical, 2 high)
  2. app/reports/sales.py       (3 critical, 5 high)
  3. app/services/inventory.py  (1 critical, 3 high)
═══════════════════════════════════════════════════
```

### Score bands

| Score | Status |
|---|---|
| 85–100 | Ready with minor review |
| 70–84 | Moderate migration risk |
| 50–69 | High migration risk |
| Below 50 | Not ready for cutover |

### Scoring formula

```
Readiness Score = 100
  − (critical_findings × 4)
  − (high_findings × 2)
  − (medium_findings × 0.5)
  − (dynamic_sql_unresolved × 1.5)
  − (stored_proc_dependencies × 2)
  − (critical_tables_with_risk × 3)
  + (validated_fixes_ratio × 10)
```

`validated_fixes_ratio` = (fixes with status `VALIDATED`) / (total non-SAFE findings). Bonus for codebases where automated fixes are available.

Floor: 0. Ceiling: 100.

### Why this differentiates

Migration tools today produce reports. They do not produce a single trackable number that a tech lead can put on a dashboard, watch over time, or use as a release-readiness gate. The Readiness Score makes "are we ready to migrate?" answerable in one number — and trends over scans show whether remediation is making progress.

---

## 21. Issue Categories

The thirteen categories the rule catalog covers across MVP and roadmap:

1. **SQL dialect incompatibility** — pattern exists in source dialect but not in PostgreSQL or behaves differently
2. **Unsupported function** — function call has no direct PostgreSQL equivalent
3. **Data type mismatch** — column type or cast that does not map cleanly
4. **Identifier quoting issue** — backticks, brackets, case-folding rules
5. **Pagination syntax issue** — `LIMIT offset, count`, `ROWNUM`, `TOP n`
6. **JSON function mismatch** — `JSON_EXTRACT`, `JSON_VALUE`, `->`, `->>`, `#>>`, MongoDB-style queries
7. **Stored procedure risk** — code calls a stored procedure that itself needs migration
8. **ORM mapping risk** — ORM features emitting dialect-specific SQL
9. **Dynamic SQL risk** — runtime-constructed SQL the parser cannot fully analyze
10. **Transaction behavior risk** — implicit commit semantics, isolation levels
11. **Case-sensitivity risk** — MySQL case-insensitive vs Postgres quoted-identifier rules
12. **Date/time behavior risk** — `DATE` semantics, time zone handling, `SYSDATE` vs `NOW()`, MySQL zero dates
13. **NoSQL-to-relational redesign risk** — embedded documents, array fields, schema-on-read patterns (V3)

Each rule tags its category. The dashboard supports filter-by-category.

---

## 22. SQL Fix Validation Layer

LLMs propose fixes; the validation layer verifies them. No fix is presented as `VALIDATED` without passing the validation pipeline.

### Validation pipeline

```
LLM-proposed fix SQL
   ↓
Step 1 — sqlglot parse with target_dialect=postgresql
   ↓ (if parse fails)
   FAILED_VALIDATION
   ↓ (if parse succeeds)
Step 2 — Replace literals with placeholders, build PREPARE statement
   ↓
Step 3 — PREPARE in sandboxed Postgres container
   ↓ (if PREPARE fails)
   NEEDS_REVIEW (syntactically valid but plan generation failed)
   ↓ (if PREPARE succeeds)
Step 4 — EXPLAIN (no execution)
   ↓ (if EXPLAIN succeeds)
   VALIDATED
```

### Confidence badges

| Status | Meaning |
|---|---|
| `VALIDATED` | Parsed cleanly; PREPARE and EXPLAIN succeeded against a real Postgres instance |
| `NEEDS_REVIEW` | Parsed cleanly but PREPARE/EXPLAIN failed (often due to schema mismatch in sandbox); fix is likely correct but needs human eyes |
| `FAILED_VALIDATION` | Did not parse as PostgreSQL syntax; fix is rejected and re-proposal is triggered |

### Sandbox details

- Ephemeral PostgreSQL container per validation run
- A minimal "shadow schema" auto-generated from the source schema (just enough for PREPARE to succeed)
- Container reset per fix to prevent cross-fix interference
- Timeout: 5 seconds per validation

### Why this differentiates

LLM-only migration tools propose fixes and stop. Engineers then have to verify them by hand, which defeats the value. MigrationLens validates before presenting. A `VALIDATED` badge is a trust signal: this fix has been proven to be at minimum syntactically correct PostgreSQL.

---

## 23. Dynamic SQL Risk Tracing

A class of migration failures hides in runtime-constructed queries. Static analyzers that ignore them produce false negatives. MigrationLens flags them with explicit confidence indicators.

### Patterns detected

```python
# Pattern 1: string concatenation
query = "SELECT * FROM " + table_name

# Pattern 2: f-string interpolation
query = f"SELECT * FROM users WHERE id = {user_id}"

# Pattern 3: %-formatting
query = "SELECT * FROM %s" % table_name

# Pattern 4: .format()
query = "SELECT * FROM {}".format(table_name)

# Pattern 5: building queries piecewise
base = "SELECT * FROM orders"
query = base + " LIMIT 20, 10"
```

### Finding format

```
File:           app/services/search.py
Line:           47
Pattern:        f"SELECT * FROM users WHERE id = {user_id}"
Category:       Dynamic SQL risk
Risk Level:     DYNAMIC_SQL_REVIEW_REQUIRED
Severity:       Medium
Risk Score:     45 (confidence component reduced to 40)

Reason:
SQL is constructed at runtime via f-string interpolation. The full query
text cannot be statically parsed, so PostgreSQL compatibility cannot be
fully verified. Additionally, this pattern is vulnerable to SQL injection.

Recommended action:
  1. Rewrite using parameterized SQL: cursor.execute("SELECT * FROM users
     WHERE id = %s", (user_id,))
  2. Add migration compatibility tests that exercise this code path against
     a PostgreSQL instance.
```

### Confidence tiers

- **High confidence dynamic risk** — fragments contain known dialect-specific tokens (`LIMIT 10, 5`, backticks, `JSON_EXTRACT`)
- **Medium confidence** — runtime-built but no obvious dialect tokens; flagged for review
- **Low confidence** — minimal runtime construction (e.g., parameter binding); flagged at low severity

### Why this differentiates

Dynamic SQL is where real production migrations break. A tool that ignores it produces a false sense of safety. MigrationLens flags every dynamic SQL touchpoint with appropriate confidence calibration — making the unknowns explicit rather than invisible.

---

## 24. ORM Migration Risk Module

The MVP's ORM module covers SQLAlchemy. V4 extends to Hibernate (Java), Sequelize/Prisma (Node), EF Core (.NET).

### SQLAlchemy patterns detected

| Pattern | Risk | Why |
|---|---|---|
| `text("SELECT ... LIMIT 10, 5")` | WILL_BREAK | Raw SQL with MySQL pagination |
| `from sqlalchemy.dialects.mysql import ...` | MIGHT_BREAK | MySQL-specific imports may not have Postgres equivalents |
| Column types `mysql.TINYINT`, `mysql.MEDIUMTEXT`, `mysql.LONGBLOB` | WILL_BREAK | MySQL-specific column types |
| `func.group_concat(...)` | WILL_BREAK | MySQL function; Postgres uses `string_agg` |
| `mysql_charset='utf8mb4'`, `mysql_engine='InnoDB'` in `__table_args__` | MIGHT_BREAK | MySQL-only table options ignored on Postgres |
| Hardcoded MySQL connection URL (`mysql://`, `mysql+pymysql://`) | WILL_BREAK | Connection string must be updated |
| Backtick identifiers in raw SQL | MIGHT_BREAK | Postgres uses double quotes |
| Custom `TypeDecorator` with MySQL-specific behavior | MIGHT_BREAK | Bind/result processors may assume MySQL semantics |
| Stored procedure call via `session.execute(text("CALL ..."))` | MIGHT_BREAK | Procedure body needs migration; call site may also need update |
| `func.json_extract(...)` | WILL_BREAK | MySQL JSON; Postgres uses `->>` |

### Detection mechanism

The module analyzes Python code at the AST level for:
- `import` statements importing from `sqlalchemy.dialects.mysql`
- Column type assignments using MySQL-specific types
- Function call patterns matching `func.<mysql_function>`
- String literal arguments to `text()` (delegated to the SQL parser)
- Configuration dicts in `__table_args__`
- Connection URL string literals

Each detection produces a finding with the same risk-scoring and validation pipeline as a raw-SQL finding.

### Why this differentiates

Backend applications today are dominated by ORMs. A migration tool that only analyzes raw SQL misses most of the application surface. The ORM module makes MigrationLens useful for real-world Python backends, not just SQL scripts.

---

## 25. SARIF and GitHub Code Scanning Output

SARIF (Static Analysis Results Interchange Format, OASIS standard 2.1.0) is the format GitHub Code Scanning consumes natively. SARIF export turns MigrationLens into a CI/CD-native linter.

### Export targets per scan

```
reports/
├── migrationlens_report.md        # human-readable
├── migrationlens_findings.json    # full structured data
├── migrationlens.sarif            # CI/GitHub Code Scanning
└── migrationlens_blast_radius.html # interactive graph
```

### SARIF mapping

Each MigrationLens finding maps to a SARIF `result` object:

| MigrationLens field | SARIF field |
|---|---|
| `rule_id` | `result.ruleId` |
| `severity` | `result.level` (`error` / `warning` / `note`) |
| `risk_score` | `result.rank` (0–100) |
| `file` + `line` | `result.locations[0].physicalLocation` |
| `pattern` | `result.message.text` (snippet) |
| `explanation` | `result.message.markdown` |
| `fix_suggestion` | `result.fixes[0].artifactChanges` |
| `validation_status` | `result.properties.validation_status` |

### CI integration

```yaml
# .github/workflows/migrationlens.yml
- name: Run MigrationLens
  run: |
    python -m migrationlens scan \
      --code-path . \
      --schema-file db/source-schema.sql \
      --target postgresql \
      --output-sarif reports/migrationlens.sarif

- name: Upload SARIF to GitHub Code Scanning
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: reports/migrationlens.sarif
```

After upload, findings appear in the repository's **Security → Code scanning** tab alongside CodeQL and other static analysis results.

### Positioning

> *MigrationLens runs locally during development, in CI as a check, or inside GitHub Code Scanning as a PostgreSQL migration-risk linter.*

In V1, SARIF is generated locally and can be uploaded manually or via the workflow above. V4 ships a GitHub App for automated PR-comment integration.

### Why this differentiates

No existing migration tool produces SARIF. Developers expect modern code-quality tools to integrate with their CI surface. MigrationLens is the first PostgreSQL migration tool to do so.

---

## 26. Demo Scenarios

Three pre-loaded demos. Each is loadable in the Streamlit app via a "Try a demo" dropdown — no setup required.

### Demo 1 — Sakila MySQL → PostgreSQL with a Flask App
Sakila is the canonical MySQL sample database (16 tables, FKs, stored procedures, triggers, views). A purpose-built Flask app (~300 lines) accompanies it with at least these risky patterns:
- `LIMIT offset, count` pagination
- `JSON_EXTRACT` on `customer.profile`
- `GROUP_CONCAT` aggregation
- Backtick-quoted identifiers in raw SQL
- `func.group_concat(...)` in SQLAlchemy
- f-string SQL construction
- `mysql_charset` table args
- Hardcoded `mysql+pymysql://` connection URL

Expected findings: ~14, mixed severities, multiple categories. Migration Readiness Score: ~62.

### Demo 2 — MongoDB sample_mflix → PostgreSQL with a FastAPI Service (V3 preview)
A trimmed `sample_mflix` (500 documents) and a small FastAPI service using `pymongo` with `$elemMatch`, `$lookup`, `$regex`. In MVP this demo renders preview findings labeled as V3 features.

### Demo 3 — Oracle HR Schema (DDL upload) → PostgreSQL with a Python Service (V2 preview)
The public Oracle HR schema as DDL with stored procedures using `CONNECT BY`, `MERGE INTO`, `ROWNUM`, `SYS_CONNECT_BY_PATH`. A Python service hits these features through raw queries. In MVP this demo renders preview findings labeled as V2 features.

The MVP is honest about which demos use live rules versus preview future capability.

---

## 27. Sample Findings

Eight representative findings from the MVP rule engine on Demo 1.

### Finding 1 — JSON_EXTRACT

```
Rule:           MYSQL_JSON_001
File:           app/routes/customer.py
Line:           84
Pattern:        JSON_EXTRACT(customer.profile, '$.city')
Category:       JSON function mismatch
Risk Level:     WILL_BREAK
Severity:       Critical
Risk Score:     92
Touchpoint:     customer.profile (column, type=JSON)

Reason:
MySQL's JSON_EXTRACT and JSON path syntax ($.city) are not directly
compatible with PostgreSQL. PostgreSQL uses ->, ->>, #>, #>> operators.

Suggested PostgreSQL Fix:
    customer.profile ->> 'city'

Validation: VALIDATED (sqlglot parse OK, Postgres EXPLAIN succeeded)
```

### Finding 2 — MySQL pagination

```
Rule:           MYSQL_LIMIT_001
File:           app/reports/sales.py
Line:           112
Pattern:        LIMIT 20, 10
Category:       Pagination syntax issue
Risk Level:     WILL_BREAK
Severity:       Critical
Risk Score:     85

Reason:
MySQL supports LIMIT offset, count. PostgreSQL only supports
LIMIT count OFFSET offset.

Suggested PostgreSQL Fix:
    LIMIT 10 OFFSET 20

Validation: VALIDATED
```

### Finding 3 — GROUP_CONCAT

```
Rule:           MYSQL_AGG_001
File:           app/reports/customer_summary.py
Line:           67
Pattern:        GROUP_CONCAT(film_id SEPARATOR ', ')
Category:       Unsupported function
Risk Level:     WILL_BREAK
Severity:       Critical
Risk Score:     88

Reason:
GROUP_CONCAT does not exist in PostgreSQL. Use string_agg with explicit
separator and ORDER BY for deterministic results.

Suggested PostgreSQL Fix:
    string_agg(film_id::text, ', ' ORDER BY film_id)

Validation: VALIDATED
```

### Finding 4 — Backtick identifiers

```
Rule:           MYSQL_IDENT_001
File:           app/models/order.py
Line:           39
Pattern:        SELECT * FROM `orders` WHERE `customer_id` = ?
Category:       Identifier quoting issue
Risk Level:     MIGHT_BREAK
Severity:       Medium
Risk Score:     55

Reason:
PostgreSQL uses double quotes for quoted identifiers. MySQL backticks
are not recognized.

Suggested PostgreSQL Fix:
    SELECT * FROM "orders" WHERE "customer_id" = ?

Validation: VALIDATED
```

### Finding 5 — SQLAlchemy func.group_concat

```
Rule:           MYSQL_ORM_SQLA_001
File:           app/services/reports.py
Line:           23
Pattern:        func.group_concat(Film.title)
Category:       ORM mapping risk
Risk Level:     WILL_BREAK
Severity:       Critical
Risk Score:     86

Reason:
SQLAlchemy's func.group_concat emits MySQL-specific GROUP_CONCAT.
Replace with func.string_agg for PostgreSQL.

Suggested PostgreSQL Fix:
    func.string_agg(Film.title, ', ')

Validation: VALIDATED
```

### Finding 6 — Dynamic SQL construction

```
Rule:           DYNAMIC_SQL_001
File:           app/services/search.py
Line:           47
Pattern:        f"SELECT * FROM {table} WHERE id = {user_id}"
Category:       Dynamic SQL risk
Risk Level:     DYNAMIC_SQL_REVIEW_REQUIRED
Severity:       Medium
Risk Score:     45 (confidence reduced)

Reason:
SQL constructed at runtime via f-string. Full text cannot be statically
parsed; PostgreSQL compatibility cannot be fully verified. Also
SQL-injection vulnerable.

Recommended action:
    Rewrite as parameterized SQL:
    cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))

Validation: NEEDS_REVIEW (cannot validate dynamic SQL automatically)
```

### Finding 7 — Stored procedure call

```
Rule:           MYSQL_PROC_001
File:           app/services/inventory.py
Line:           203
Pattern:        session.execute(text("CALL rewards.calculate_tier(:cid)"))
Category:       Stored procedure risk
Risk Level:     WILL_BREAK
Severity:       Critical
Risk Score:     78
Schema dependency: rewards.calculate_tier (procedure)

Reason:
The application calls a MySQL stored procedure. Schema introspection
shows the procedure body uses DECLARE HANDLER, SIGNAL SQLSTATE, and
IF...END IF — none of which are PostgreSQL syntax. The procedure body
must be rewritten in PL/pgSQL. The call site CALL syntax works in both.

Suggested PostgreSQL action:
    Call site: no change.
    Procedure body: rewrite in PL/pgSQL using CREATE OR REPLACE PROCEDURE.

Cross-references:
    Same procedure called from app/services/billing.py:67 and
    app/cron/nightly_rewards.py:18.

Validation: NEEDS_REVIEW (procedure body migration is out of MigrationLens scope)
```

### Finding 8 — Hardcoded MySQL connection URL

```
Rule:           MYSQL_CONN_001
File:           app/config/database.py
Line:           12
Pattern:        DATABASE_URL = "mysql+pymysql://user:***@host/db"
Category:       SQL dialect incompatibility
Risk Level:     WILL_BREAK
Severity:       Critical
Risk Score:     80

Reason:
Hardcoded MySQL driver URL. After migration, the application must use
postgresql+psycopg2:// or similar.

Suggested PostgreSQL Fix:
    DATABASE_URL = "postgresql+psycopg2://user:***@host/db"

Notes:
    Connection string credentials are masked in the report. Never
    commit credentials to source control; use environment variables
    or a secrets manager.

Validation: VALIDATED (string format check only)
```

---

## 28. Benchmark and Evaluation Plan

### Benchmark layout

```
data/benchmark/
├── mysql_risky_queries.py          # 30 risky + 30 safe seeded patterns
├── oracle_risky_queries.py         # 25 risky + 20 safe (V2 fixtures)
├── mongo_risky_queries.py          # 20 risky + 15 safe (V3 fixtures)
├── orm_risky_patterns.py           # 15 SQLAlchemy patterns
├── dynamic_sql_patterns.py         # 12 dynamic SQL patterns
├── expected_findings.json          # ground truth
├── manual_fix_validation.md        # 10+ manually validated fixes
└── README.md                       # benchmark documentation
```

### Measurable success criteria

1. **Detection recall ≥ 90%** on seeded risky MySQL patterns
2. **False-positive rate < 15%** on seeded safe patterns
3. **Severity calibration**: ≥90% of seeded WILL_BREAK patterns score above 65
4. **Time-to-report ≤ 60 seconds** for Demo 1 (cold cache, developer laptop)
5. **At least 10 SQL fixes validated** via sqlglot + Postgres sandbox; results recorded in `manual_fix_validation.md`
6. **SARIF generation succeeds** and validates against the SARIF 2.1.0 schema
7. **Blast-radius graph produced** with file → function → query → table → column edges, queryable via dashboard
8. **Scale check**: scan a synthetic 100-file Python repository without errors or memory issues
9. **Migration Readiness Score** computes consistently across reruns of the same input

### Evaluation harness

```
python -m migrationlens.benchmark --against=mysql --out=reports/benchmark_latest.md
```

CI runs this on every commit and fails if recall drops below 90% or false-positive rate rises above 15%. Latest results committed to the repository for transparency.

### Honest framing

This is a self-administered evaluation on a curated dataset. Not a third-party study. Future versions may extend evaluation to public open-source projects (Django sample apps, Flask example projects) for broader coverage.

---

## 29. Tech Stack

| Layer | Choice | Rationale |
|---|---|---|
| Language | Python 3.11 | Existing portfolio convention |
| LLM | Gemini 2.5 Flash (`gemini-2.5-flash-preview-04-17`) | User-locked; fast, low-cost, function-calling |
| Agent / orchestration | LangGraph | Multi-step state machine |
| Code parsing | tree-sitter + tree-sitter-python | AST-grade parsing |
| SQL parsing | sqlglot | Multi-dialect AST + transpilation |
| Source DB drivers | SQLAlchemy 2.x, psycopg2, PyMySQL, pymongo | Standard |
| DDL parsing | sqlglot + custom Oracle handler | No live Oracle required |
| Vector store | pgvector | Operational simplicity |
| Rules format | YAML, validated by pydantic | Human-editable, community-contributable |
| Configuration | pydantic Settings | Type-safe, env-aware |
| UI | Streamlit | Existing convention |
| Charts | Plotly with `CHART_THEME` (no `xaxis`/`yaxis` keys at top level) | Existing convention |
| Graph | networkx + Plotly | Blast-radius visualization |
| Templating | Jinja2 | Markdown and HTML reports |
| SARIF | sarif-om | Standard SARIF library |
| Secrets redaction | regex + custom rule list | Auditable |
| Sandbox Postgres | testcontainers-python | Per-fix ephemeral Postgres |
| Tests | pytest + testcontainers | Real Postgres in tests |
| Containerization | Docker + docker-compose | Existing convention |
| CI | GitHub Actions | Existing convention |
| Deployment | Hugging Face Spaces (Docker SDK) → `yaswtutu-migrationlens.hf.space` | Existing convention |
| License | MIT | Permissive, contribution-friendly |

---

## 30. Internal PostgreSQL Storage Data Model

All scan data lives in the `migrationlens_meta` schema. Tables enable auditability, historical comparison, blast-radius queries, and pgvector retrieval.

| Table | Purpose |
|---|---|
| `migrationlens_meta.scans` | One row per scan run. Columns: `scan_id` (UUID PK), `started_at`, `completed_at`, `status`, `repo_path`, `repo_commit_sha`, `source_db_descriptor` (JSONB), `target_dialect`, `rule_catalog_version`, `total_findings`, `readiness_score`, `config` (JSONB). |
| `migrationlens_meta.files` | Files scanned. Columns: `file_id`, `scan_id` (FK), `path`, `language`, `size_bytes`, `lines_of_code`, `sha256`. |
| `migrationlens_meta.functions` | Functions/methods detected by tree-sitter. Columns: `function_id`, `file_id` (FK), `name`, `start_line`, `end_line`, `signature`, `docstring`. |
| `migrationlens_meta.touchpoints` | Database interactions found in code. Columns: `touchpoint_id`, `function_id` (FK), `kind` (raw_sql / orm_call / proc_call / dynamic_sql), `raw_text`, `start_line`, `end_line`, `parsed_sql_ast` (JSONB, nullable). |
| `migrationlens_meta.schema_objects` | Source schema objects discovered. Columns: `object_id`, `scan_id` (FK), `object_type` (table / column / view / proc / trigger), `parent_id` (FK self), `name`, `properties` (JSONB — types, constraints, etc.). |
| `migrationlens_meta.rules` | Snapshot of rule catalog at scan time. Columns: `rule_id`, `scan_id` (FK), `rule_definition` (JSONB), `version`. Enables reproducibility. |
| `migrationlens_meta.findings` | The findings themselves. Columns: `finding_id`, `scan_id` (FK), `rule_id` (FK), `touchpoint_id` (FK, nullable), `category`, `severity`, `risk_level`, `risk_score`, `confidence`, `message`, `pattern_text`, `created_at`. |
| `migrationlens_meta.fix_suggestions` | LLM-proposed fixes. Columns: `fix_id`, `finding_id` (FK), `proposed_sql`, `proposed_code`, `explanation`, `model_name`, `model_version`, `prompt_hash`, `created_at`. |
| `migrationlens_meta.fix_validations` | Validation results. Columns: `validation_id`, `fix_id` (FK), `sqlglot_parse_status`, `prepare_status`, `explain_status`, `final_status` (`VALIDATED` / `NEEDS_REVIEW` / `FAILED_VALIDATION`), `error_message`, `validated_at`. |
| `migrationlens_meta.blast_radius_edges` | Graph edges. Columns: `edge_id`, `scan_id` (FK), `source_node_type`, `source_node_id`, `target_node_type`, `target_node_id`, `edge_type` (`contains` / `executes` / `touches` / `accesses` / `has_finding` / `proposes`), `metadata` (JSONB). Indexed for graph traversal. |
| `migrationlens_meta.embeddings` | pgvector embeddings of findings, code snippets, and fixes for cross-scan retrieval. Columns: `embedding_id`, `entity_type`, `entity_id`, `embedding` (vector), `model`, `created_at`. HNSW index on `embedding`. |

This data model makes every scan reproducible, auditable, and queryable via plain SQL. Engineering teams who want to write custom dashboards on top of MigrationLens results can do so without touching the application code.

---

## 31. Security and Privacy

**Local-first execution.** Scanner runs on the user's machine or controlled environment. Code is not uploaded by default.

**Secrets redaction before LLM calls.** Before any snippet is sent to Gemini, the redactor strips:
- AWS access keys, secret keys, session tokens
- GCP service account JSON
- Database connection strings (`postgres://`, `mysql://`, `mongodb://`)
- Generic high-entropy tokens
- `.env`-style key-value pairs
- Bearer tokens

The redaction layer has its own test suite. Tests verify that known secret patterns are removed and the redacted snippet still parses as valid code.

**`.env` and secrets-file detection.** Repo walker refuses to read `.env*`, `*.pem`, `*.key`, `secrets.*`, `credentials.*` by default. Opt-in requires explicit warning.

**Connection string masking in reports.** Connection strings appearing in findings have credentials replaced with `***`.

**Minimal LLM payloads.** LLM receives only the snippet that triggered a rule, the rule description, and the relevant schema context — never full files.

**No code retention by default.** Snippets are stored in the local Postgres findings store but the cross-project memory feature is opt-in and clearly labeled.

**Audit log.** Every scan creates a `migrationlens_meta.scans` row recording start time, end time, repo path, source DB descriptor, rule catalog version, findings counts. Reproducible and auditable.

**Threat model documented.** `docs/security.md` describes what MigrationLens protects against (accidental secret leakage to LLM) and what it does not (a malicious actor with local access).

---

## 32. Definition of Done

MVP is "done" when all are true:

- [ ] Three demo scenarios load and run end-to-end in Streamlit
- [ ] Demo 1 produces ≥10 findings with mixed severity
- [ ] Demos 2 and 3 render preview findings labeled as V2/V3 features
- [ ] YAML rule catalog has ≥25 rules, all with passing test fixtures
- [ ] Blast-radius graph renders for Demo 1 with file/function/query/table/column edges
- [ ] Migration Readiness Score computes for Demo 1
- [ ] SQL Fix Validation Layer marks ≥10 fixes as VALIDATED across demos
- [ ] SARIF export validates against SARIF 2.1.0 schema
- [ ] Markdown and JSON exports work
- [ ] Benchmark recall ≥90% on seeded MySQL patterns
- [ ] Benchmark false-positive rate <15%
- [ ] Time-to-report ≤60 seconds on Demo 1 (cold cache)
- [ ] pytest suite ≥30 tests, all passing
- [ ] CI green on fresh clone with benchmark gating
- [ ] HF Space serves Demo 1 in <60 seconds
- [ ] No secrets in git history (`git-secrets` in CI)
- [ ] LICENSE (MIT) present
- [ ] `docs/security.md` present
- [ ] `docs/scope_freeze.md` (this document) committed at v3.0
- [ ] `docs/rule_authoring.md` documents rule contribution

---

## 33. Build Timeline

Realistic 18–24 day plan accounting for the M.Tech schedule and the additional differentiators in v3.0. Day count is calendar days; assume ~3–5 productive hours per day.

| Days | Phase | Deliverables |
|---|---|---|
| 1–2 | **Research and final scope** | This charter committed; LangGraph hello-world; Gemini smoke test; tree-sitter and sqlglot verified in Docker |
| 3–4 | **Repo scaffolding** | `.gitignore`, `pyproject.toml`, `docker-compose.yml` (Postgres + pgvector), CI skeleton, Streamlit shell, `migrationlens_meta` schema |
| 5–6 | **Code parser and dynamic SQL tracer** | `parsing.code_parser`, `parsing.dynamic_sql_tracer`; tests against fixtures |
| 7 | **SQL parser and schema reader** | `parsing.sql_parser`, `connectors.schema_reader` for MySQL DDL + live |
| 8–9 | **Rule engine and YAML rule catalog** | `rules.engine`, rule format spec, first 25+ rules with test fixtures |
| 10 | **Schema mapper and risk scorer** | `mapping.schema_mapper`, `scoring.risk_scorer`; integration tests |
| 11 | **ORM Migration Risk Module** | `orm.sqlalchemy_module` with 10+ pattern detections |
| 12 | **LLM explainer + secrets redaction** | `llm.gemini_client`, `llm.explainer`, `security.redactor` with tests |
| 13–14 | **SQL Fix Validation Layer** | `validation.sql_validator` with sqlglot + sandboxed Postgres `PREPARE`/`EXPLAIN` |
| 15 | **Blast Radius Graph** | `graph.blast_radius`; edge persistence; networkx queries |
| 16 | **Migration Readiness Score** | `scoring.readiness_score`; formula calibration on demo data |
| 17 | **Storage layer + pgvector** | `storage.postgres_store` with all tables from §30; embeddings persistence |
| 18–19 | **Streamlit dashboard** | Multi-page UI: configure, scan, findings list, blast-radius visualization, readiness score, finding detail |
| 20 | **Reports: Markdown + JSON + SARIF** | `reporting.markdown_report`, `reporting.html_report`, `reporting.sarif_exporter` |
| 21 | **Demo data and benchmark** | Sakila + Flask app, preview demos, `expected_findings.json`, benchmark harness |
| 22 | **Tests, CI hardening, benchmark gating** | Reach 30+ test target; CI runs benchmark and fails on regression |
| 23 | **Docker and HF deployment** | Dockerfile optimized; HF Space configured; Demo 1 verified live |
| 24 | **README, polish, launch assets** | README with diagram + GIF + benchmark + three demos; LinkedIn post; interview pitch; resume bullets; security doc; rule-authoring doc |

If days 1–22 stay on schedule, days 23–24 are polish. If they slip, days 23–24 absorb the slip.

---

## 34. Build Order Priority

Build order is non-trivial because many components depend on each other. Following this order minimizes rework:

**Phase 1 — Foundation (must work before anything else)**
1. Repo scaffolding + `.gitignore`
2. Docker Compose with Postgres + pgvector
3. `migrationlens_meta` schema migrations
4. Streamlit shell with placeholder pages

**Phase 2 — Parsing and detection (the deterministic core)**
5. tree-sitter code parser
6. sqlglot SQL parser
7. MySQL schema reader (DDL + live)
8. Dynamic SQL tracer
9. YAML rule format and rule loader
10. Rule engine with first 5 rules

**Phase 3 — Mapping and scoring**
11. Schema mapper
12. Risk scorer
13. Expand rule catalog to 25+ rules
14. ORM Migration Risk Module

**Phase 4 — LLM and validation**
15. Secrets redactor
16. Gemini client + explainer
17. SQL Fix Validation Layer (sqlglot + Postgres sandbox)

**Phase 5 — Graph and aggregation**
18. Blast Radius Graph builder
19. Migration Readiness Score
20. Storage layer (writes from all upstream modules)

**Phase 6 — Reports and UI**
21. Markdown report
22. JSON report
23. SARIF exporter
24. Streamlit dashboard with all pages

**Phase 7 — Quality and shipping**
25. Demo data
26. Benchmark harness
27. Test suite to 30+
28. CI green
29. HF deployment
30. README + launch assets

**Critical-path observation:** the SQL Fix Validation Layer (Phase 4, step 17) is the single most novel component and the highest implementation risk. Build it earlier rather than later so its risks surface early.

---

## 35. GitHub Deliverables

- `README.md` with badges (CI, license, Python, HF Space, benchmark recall), tagline, demo GIF, problem statement (compressed), one-paragraph "what it does", architecture diagram (PNG + `.mmd`), three demo walkthroughs, benchmark table, "Try Demo" button → HF Space, local setup (one command), Docker setup, deployment instructions, limitations, V2/V3/V4 roadmap, interview pitch, resume bullets, LinkedIn launch post, contributing guide pointer
- `LICENSE` (MIT)
- `docs/scope_freeze.md` (this charter, v3.0)
- `docs/architecture.md` (deep dive)
- `docs/security.md` (threat model, redaction)
- `docs/rule_authoring.md` (rule contribution guide)
- `docs/sarif_integration.md` (SARIF + GitHub Code Scanning setup)
- `docs/launch_assets/linkedin_post.md`
- `docs/launch_assets/interview_pitch.md`
- `rules/catalog/` (all YAML rules with fixtures)
- `data/benchmark/` (full benchmark dataset)
- `data/benchmark/manual_fix_validation.md`
- `reports/sample_report.md` (real generated sample committed)
- `reports/sample_report.sarif` (real SARIF sample)
- `reports/benchmark_latest.md` (regenerated by CI)
- `assets/architecture.png`, `assets/blast_radius_demo.gif`, `assets/dashboard_screenshot_*.png`, `assets/demo.gif`
- `.github/workflows/ci.yml` (lint + test + benchmark + SARIF upload demo)
- `Dockerfile`, `docker-compose.yml`
- `pyproject.toml`, `pytest.ini`, `mypy.ini`
- `tests/` (unit + integration + rule-fixture suite)

---

## 36. Resume Bullets

**For data engineering / backend roles:**
> Built MigrationLens, an open-source PostgreSQL migration-risk linter for application code that combines tree-sitter AST parsing, sqlglot SQL analysis, a versioned YAML rule catalog (Semgrep-style), schema-aware risk mapping, and a sandboxed PostgreSQL fix-validation layer; produces blast-radius graphs (file → function → query → table → column), migration readiness scores, and SARIF output for GitHub Code Scanning, achieving ≥90% recall on a benchmark of seeded MySQL risk patterns.

**For AI / GenAI / agentic engineering roles:**
> Designed MigrationLens, a deterministic-first migration risk linter with an LLM-assisted explanation and fix-suggestion layer (Gemini 2.5 Flash via LangGraph); architected separation of detection (parser + rule engine) from remediation (LLM) with downstream sqlglot + sandboxed Postgres validation marking each fix VALIDATED / NEEDS_REVIEW / FAILED_VALIDATION, with pgvector-indexed cross-project memory and explicit secrets redaction before LLM calls.

**For platform / database / migration-focused roles:**
> Built MigrationLens, an application-code-level PostgreSQL migration-risk linter complementing existing schema/data tools (Ora2Pg, AWS SCT, pgloader, EDB) by detecting dialect incompatibilities directly in source code; ships a 25+ rule YAML catalog covering 13 issue categories, ORM-aware analysis (SQLAlchemy MySQL patterns), dynamic SQL risk tracing, and engineering-ready outputs in markdown, JSON, and SARIF for GitHub Code Scanning.

---

## 37. LinkedIn Launch Post

```
PostgreSQL migrations fail at high rates — Gartner data suggests around
83% of database migration projects exceed budget or timeline. The cause
is rarely the migration itself; it is undiscovered application-level
dependencies that surface only after cutover.

I built MigrationLens to address that gap.

It's an open-source PostgreSQL migration-risk linter for application
code — think Semgrep or ESLint, but for PostgreSQL migration risks.

How it works:
  → tree-sitter parses the application code
  → sqlglot parses extracted SQL statements
  → a YAML rule catalog (versioned, testable, contributable) flags
    dialect risks across 13 categories
  → a four-component risk score and severity label is assigned
  → Gemini 2.5 Flash explains each finding and proposes a Postgres fix
  → the SQL Fix Validation Layer parses the fix with sqlglot and
    sandbox-validates it against a real PostgreSQL container,
    marking each fix VALIDATED / NEEDS_REVIEW / FAILED_VALIDATION
  → a blast-radius graph traces every finding from
    file → function → query → table → column → fix
  → a Migration Readiness Score (0–100) summarizes the repository
  → results export as markdown, JSON, and SARIF for GitHub Code Scanning

Architecturally, detection is deterministic and the LLM is downstream.
The rule engine is the source of truth; the LLM adds explanation and
remediation; sqlglot and a Postgres sandbox validate fixes before they
are presented as VALIDATED. This is a deliberate alternative to
LLM-only tools that hallucinate fixes for code they did not parse.

Benchmark on the included MySQL risky-pattern dataset:
  → ≥90% recall
  → <15% false-positive rate
  → 60-second time-to-report on the demo repo
  → 10+ manually-validated fixes against PostgreSQL 16

MigrationLens runs locally during development, in CI/CD as a
pre-cutover check, or inside GitHub Code Scanning as a migration-risk
linter. It is complementary to Ora2Pg, AWS SCT, pgloader, and
EDB Migration Toolkit — they convert schemas and data; this analyzes
the application code that calls them.

Live demo:   yaswtutu-migrationlens.hf.space
Repository:  github.com/yaswankum2622-code/migrationlens
License:     MIT

Roadmap: V2 adds Oracle (ROWNUM, CONNECT BY, MERGE, NVL, PL/SQL);
V3 adds MongoDB and JSON; V4 brings GitHub PR comments and
multi-language scanning (Java, Node, .NET).

Feedback welcome — particularly from anyone who has run a Postgres
migration recently.

#PostgreSQL #DatabaseMigration #OpenSource #DataEngineering
#StaticAnalysis #LangGraph #SARIF
```

---

## 38. Interview Pitch (60-second version)

> "MigrationLens is an open-source PostgreSQL migration-risk linter for application code. The motivating observation is that most migrations fail because of undiscovered application-code dependencies, not because of schema or data conversion — schema converters like Ora2Pg and AWS SCT solve those well. The gap is on the application side.
>
> The tool walks a Python codebase using tree-sitter, extracts SQL with sqlglot, reads the source schema, and runs a deterministic rule engine over a YAML rule catalog. The catalog is versioned and community-contributable — modeled on Semgrep and ESLint. Each finding gets a four-component risk score and is mapped through a blast-radius graph from file to function to query to table to column to a proposed fix.
>
> The architectural commitment is separating detection from remediation. The rule engine and parsers are the source of truth; the LLM proposes fixes downstream. Then the SQL Fix Validation Layer parses every proposed fix with sqlglot and runs `PREPARE` and `EXPLAIN` against a sandboxed PostgreSQL container, marking each fix as VALIDATED, NEEDS_REVIEW, or FAILED_VALIDATION. This avoids the failure mode where LLM-only tools hallucinate fixes.
>
> Outputs are markdown, JSON, and SARIF — so MigrationLens runs locally, in CI, or inside GitHub Code Scanning as a migration-risk linter. The Migration Readiness Score gives engineering managers a single 0-to-100 number to track. The benchmark hits around 90% recall on seeded patterns with under 15% false positives.
>
> MVP covers MySQL → Postgres for Python apps, with SQLAlchemy-aware ORM detection. V2 adds Oracle, V3 adds MongoDB, V4 brings GitHub PR comments and multi-language support."

---

## 39. Limitations

Honest, up-front limitations included in README and dashboard footer:

- MVP supports Python source code only. Java, Node, .NET, Go, Ruby are V4.
- MVP supports MySQL DDL and live connections only. Oracle is V2 (DDL upload), MongoDB is V3.
- MVP does not execute the migration itself. Pair with Ora2Pg, AWS SCT, or pgloader.
- MVP does not auto-apply fixes. Suggested fixes are presented for engineer review.
- Dynamic SQL detection is intentionally fuzzy. Confidence scores reflect uncertainty; some patterns will be flagged with low confidence rather than skipped.
- Live Oracle and SQL Server connections are deferred to V2.
- The SQL Fix Validation Layer requires a running Postgres sandbox; in environments without Docker, fixes fall back to sqlglot-parse-only validation.
- LLM-suggested fixes — even VALIDATED ones — require human review for semantic correctness. Validation proves syntactic and basic-planning correctness, not behavioral equivalence.
- Benchmark numbers are self-administered on a curated dataset; not a third-party study.
- Performance verified on demo-scale repos (100s of files). Multi-thousand-file repos work but are not formally benchmarked in MVP.
- ORM-generated SQL is detected at the model-definition and `text()` level; query-time SQL via runtime ORM internals is not intercepted.
- Stored procedure body migration is out of scope; MigrationLens flags stored proc dependencies but does not migrate procedure bodies.

---

## 40. Final Career Positioning

This project is designed to support entry into eight role families with hiring volume in 2026.

| Role | Why MigrationLens Demonstrates Fit |
|---|---|
| **Data Engineer** | End-to-end Python pipeline; multiple data sources; schema introspection; deterministic transformations; persistence in Postgres; dashboard and reporting. |
| **Database Engineer** | Direct fluency with PostgreSQL, MySQL, JSONB, dialect differences, stored procs, indexes — demonstrated via the rule catalog itself, which is implicit Postgres expertise codified into YAML. |
| **PostgreSQL DBA** | Migration assessment is core DBA work. The Fix Validation Layer (PREPARE/EXPLAIN against a real Postgres) shows hands-on Postgres operations expertise. |
| **PostgreSQL Migration Engineer** | The role this project most directly targets. Knowledge of source-side dialects, target Postgres behavior, migration risk categories, remediation patterns, and the realistic limits of automation. |
| **Cloud Data Engineer** | Containerized deployment, CI-native SARIF output, awareness of managed Postgres options, modern developer-workflow integration. |
| **AI Engineer** | LangGraph multi-step agent design, structured Gemini prompts, deterministic-grounded LLM use, pgvector for retrieval, secrets redaction, fix-validation as a hallucination-prevention pattern. Senior-thinking AI engineering, not LLM-wrapper engineering. |
| **Backend Engineer** | Backend (Python + Postgres), frontend (Streamlit), orchestration (LangGraph), external API (Gemini), rule-engine architecture, AST work, graph data structures. Full backend stack exercised. |
| **Solution Architect** | The charter document itself is interview-grade architectural artifact: competitive analysis, defensible positioning, risk register, security model, scope discipline, roadmap. |

The project does not promise that MigrationLens itself becomes a job. It promises that building MigrationLens makes the candidate hireable into the role families above by demonstrating evidence of senior thinking, market awareness, shipping discipline, and rare combinations of skills (deterministic code analysis + agentic AI + Postgres expertise + developer-workflow integration).

---

**Document Version:** 3.0 (final, 9.5/10 uniqueness target)
**Status:** Locked, ready to begin build
**Project Owner:** Yashwanth
**Next Deliverables (after approval):** folder structure, build order detail, Codex Prompt 01 (repo scaffolding and `.gitignore`)
