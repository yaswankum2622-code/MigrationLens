# MigrationLens Interview Guide

Use this guide when you need to explain MigrationLens clearly in an interview, demo, portfolio review, or technical discussion.

## 1. One-Line Explanation

MigrationLens is a deterministic static-analysis tool that finds PostgreSQL migration risks in application code before database cutover.

## 2. Thirty-Second Version

Most migration tools handle schema and data movement, but they miss the application code that still depends on MySQL-only behavior. I built MigrationLens to scan code, detect those dialect and ORM risks, score migration readiness, map blast radius back to schema objects, validate fix templates, and export reports in Markdown, JSON, and SARIF.

## 3. Two-Minute Version

The core problem is that database migration projects usually focus on tables, indexes, and data copy. In real systems, the harder failures often come from application code: raw SQL strings, ORM dialect configuration, MySQL JSON functions, `LIMIT offset,count`, stored procedure calls, zero dates, and dynamic SQL that no schema migration tool can see.

MigrationLens addresses that application-code layer. It walks the repository, extracts database touchpoints from Python and deterministic demo scanners for other languages, parses SQL where possible, applies a YAML rule catalog, scores risk, computes a Migration Readiness Score, validates suggested fixes, and renders the result in both CLI and Streamlit. It also maps findings back to tables, columns, and routines so the team can see blast radius instead of just reading a list of linter warnings.

The project is deliberately deterministic-first. Detection does not depend on LLMs. Gemini is optional and explanation-only. That decision keeps the benchmark stable, keeps outputs auditable, and avoids a common failure mode where a “smart” migration assistant becomes hard to trust.

## 4. Why This Project Exists

### The motive

I wanted a tool that sits between schema migration tooling and code review. Existing migration products are strong at moving the database. They are weaker at finding the application behavior that will break immediately after cutover.

### Why PostgreSQL migration specifically

PostgreSQL is a common landing target when teams move away from MySQL or want stronger SQL semantics, ecosystem support, or operational consistency. But a MySQL-to-PostgreSQL move is not just “change the DSN and replay DDL.” The application usually contains many hidden dependencies on the old dialect.

### What pain it solves

- catches breakage before the cutover window
- gives a concrete backlog of migration risks
- separates “validated fix” from “needs review”
- helps teams prioritize by blast radius, not only by grep count
- provides benchmarkable evidence rather than only a pretty UI

## 5. Why I Chose This Shape Of Solution

### Why static analysis

Static analysis is the safest place to start because it is cheap to run, easy to adopt in CI, and works before any production database access is available.

### Why deterministic detection instead of LLM-first detection

I wanted reproducible results, stable tests, stable benchmark metrics, and rule-level accountability. LLMs are useful for explanation polish, but they are the wrong foundation for core detection if you want confidence and regression testing.

### Why YAML rules

YAML rules keep the policy layer inspectable and extensible. You can add or review a rule without changing parser logic every time.

### Why benchmark-backed

A migration-risk scanner that cannot measure recall and noise is hard to trust. The benchmark gives the project a concrete bar: expected findings, actual findings, recall, and approximate false-positive rate.

## 6. Architecture Walkthrough

Use this order when walking someone through the project:

1. **Repo walker**: finds supported source files.
2. **Parser layer**: Python uses AST with optional tree-sitter fallback; other demo languages use deterministic text extraction.
3. **Dynamic SQL tracer**: catches runtime string assembly.
4. **SQL parser**: uses `sqlglot` when SQL is parseable.
5. **Schema readers**: optional MySQL DDL file reader and optional live MySQL introspection.
6. **Rule engine**: applies the YAML rules and produces findings.
7. **Scoring**: risk score plus Migration Readiness Score.
8. **Schema mapping**: attaches touched tables, columns, and routines.
9. **Validation**: `sqlglot` by default, optional PostgreSQL sandbox path.
10. **Reporting and UI**: CLI, Streamlit, Markdown, JSON, SARIF, PR comment summary.

## 7. What Makes The Project Strong

- deterministic benchmark-backed core
- end-to-end pipeline, not just a parser demo
- schema-aware blast-radius mapping
- security redaction and release gate
- SARIF export and GitHub workflow integration
- optional integrations without making the default path fragile

## 8. Known Limits You Should State Honestly

- Python has the deepest analysis path
- Oracle, MongoDB, Java, Node/TypeScript, and C# are deterministic scanners, not full compiler frontends
- optional PostgreSQL PREPARE / EXPLAIN proof still depends on a local DSN
- PR comment integration is workflow-based, not a full GitHub App
- pgvector-ready storage exists, but embeddings and semantic search are not implemented

## 9. How To Explain The Screenshots

### Dashboard home

Explain that the tool is not just a linter output screen. The entry panel shows the pipeline, current demo, rule volume, and benchmark target, so a reviewer understands the product shape before seeing findings.

### Readiness overview

Explain that the low score is intentional on the Sakila demo. The point of the score is prioritization and migration planning, not vanity.

### Benchmark / security / schema impact

Explain that this is where trust comes from:

- benchmark shows recall and noise
- security shows the release gate and redaction discipline
- schema impact shows which tables and columns are actually affected

### Findings table

Explain that findings are not only text matches. They carry severity, rule ID, validation status, and schema impact fields.

### Finding details

Explain the difference between:

- a validated SQL rewrite
- a `NEEDS_REVIEW` dynamic SQL case that a tool should not overclaim

### Blast-radius graph

Explain that the graph answers “what code path and schema objects does this finding affect?” rather than only “did a regex match?”

### Export panel

Explain that teams can consume the results in different ways:

- Markdown for engineers
- JSON for automation
- SARIF for code scanning

## 10. Expected Interview Questions And Good Answers

## Basic Questions

### Q: What problem does MigrationLens solve?

It finds application-code migration risks that schema and data migration tools do not see, especially dialect-specific SQL and ORM assumptions that can break after a PostgreSQL cutover.

### Q: Why not just use grep?

Grep cannot score, deduplicate, validate fixes, map to schema objects, or distinguish connection URLs, ORM dialects, dynamic SQL, and parseable SQL findings in a structured way.

### Q: Why PostgreSQL?

Because it is a realistic migration target for many systems, and the risk surface is large enough to make application-code scanning valuable.

### Q: Why Streamlit?

It gave me a fast local product surface for demoing the pipeline and findings without overinvesting in frontend infrastructure.

## Intermediate Questions

### Q: How do you keep false positives low?

I use deterministic parsing, a rule catalog with fixtures, benchmark-backed expected findings, schema-aware mapping where possible, and conservative validation behavior. Dynamic SQL and stored procedures stay `NEEDS_REVIEW` instead of being overclaimed as automatically fixed.

### Q: How do you prevent duplicate findings?

The scanner deduplicates findings on stable keys such as rule ID, file path, line number, and matched pattern text so the report stays actionable without hiding genuinely different findings.

### Q: Why have both SQL parsing and rule matching?

Rule matching catches known migration-risk signatures, while SQL parsing improves context extraction and schema mapping. They solve related but different problems.

### Q: Why keep LLM support optional?

Detection needs to be repeatable. LLMs are helpful for explanation polish, but they should not be allowed to change the ground truth or the benchmark behavior.

### Q: How do you handle secrets?

There is a redaction layer before optional Gemini payloads and before report exposure, plus a release-gate audit that blocks publication if real secrets or unresolved secret-like strings remain.

## Advanced Questions

### Q: How would you scale this beyond demos?

I would deepen parser coverage per language, expand rule fixture coverage, add larger real-repo benchmarks, tune schema mapping against production-style SQL, and make PR workflows more configurable. The current architecture already separates parsers, rules, validation, and reporting, which is the right base for that.

### Q: Why not build the whole thing around tree-sitter from day one?

Reliability. The AST backend was already stable for Python and benchmark-sensitive. I added tree-sitter as an optional backend so I could improve extraction depth without risking the default path.

### Q: Why is blast radius useful?

Migration teams do not just need a count of issues. They need to know which files, functions, tables, columns, and routines are affected so they can estimate change scope and assign work intelligently.

### Q: What is the hardest engineering tradeoff here?

Balancing richer analysis against stability. It is easy to add clever parsing or heuristic logic that looks impressive in one demo and destabilizes the benchmark. I kept the default path deterministic and made advanced integrations optional.

### Q: How would you productionize this?

I would add repository-scale performance profiling, larger benchmark suites, repo-configurable rule packs, stronger language-specific parsers, PR diff scoping, and better persistent result browsing. I would keep the deterministic core and benchmark discipline intact.

## 11. If Someone Challenges The Project

### “Why build this if migration teams can review SQL manually?”

Manual review does not scale well across application codebases. The tool reduces search space, prioritizes risk, and gives teams a concrete starting backlog instead of relying on ad hoc grep and memory.

### “Is this just a linter?”

It is a linter in the good sense, but not only that. It includes schema context, blast radius, validation, benchmark evidence, multiple export paths, and release-gate security checks.

### “Why not make it fully automatic?”

Because overclaiming is worse than asking for review. Dynamic SQL, stored procedures, and ambiguous constructs need conservative handling.

## 12. Best Demo Narrative

If you need to demo it live, use this order:

1. Explain the migration problem in one sentence.
2. Show the dashboard home and process flow.
3. Run the Sakila scan.
4. Point to `37` findings and readiness `15.4`.
5. Show one validated finding and one `NEEDS_REVIEW` dynamic SQL finding.
6. Show schema impact and blast radius.
7. Show benchmark evidence and security release gate.
8. Close with SARIF, PR comment workflow, and generated reports.

## 13. Resume-Friendly Positioning

MigrationLens is a strong project because it demonstrates:

- static analysis
- rule-engine design
- SQL and schema reasoning
- security hygiene
- product thinking
- benchmark discipline
- CI and GitHub integration
- presentation quality through a working local dashboard
