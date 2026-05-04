# Security

MigrationLens is local-first. Source code is scanned on the local machine by default, and reports are written to the local `reports/` directory.

Secrets:

- `.env` is ignored by Git.
- `.env.example` contains only placeholder variable names.
- `GEMINI_API_KEY` is optional.
- Missing Gemini configuration never breaks scans.
- `migrationlens.security.redactor` masks known secret patterns before optional Gemini calls and before report export.
- `migrationlens.llm.gemini_client` is explanation-only. It cannot create findings, change severity, or alter deterministic detection metadata.
- `scripts/render_pr_comment.py` redacts the rendered PR summary before it is written to `reports/pr_comment.md`.
- `python -m migrationlens.security.redactor --audit . --release-gate` classifies secret-like findings and blocks public release when `REAL_SECRET` or `NEEDS_REVIEW` findings remain.
- `security_audit_allowlist.yml` allows only safe audit classifications such as placeholders, docs, tests, env variable names, and masked output.

Connection strings:

- MySQL connection URL findings are masked in finding output.
- Live MySQL introspection reads `--mysql-dsn` or `MIGRATIONLENS_MYSQL_DSN` only.
- Live MySQL DSNs are masked in CLI output and `reports/mysql_live_reader_audit.md`.
- PostgreSQL validation/storage reads `MIGRATIONLENS_POSTGRES_DSN` only and masks passwords in audit output.
- Example output shows `mysql+pymysql://***:***@host:port/database`.
- Report JSON, Markdown, and SARIF are written from redacted scan data so touchpoint snippets do not expose raw credentials.

Limitations:

- Reports may still contain non-secret source snippets from scanned code.
- Users should review generated reports before publishing them.
- Optional LLM explanation enhancement should not be used with private code unless the user accepts provider data handling terms.
- Optional Gemini requests use redacted payloads, but local deterministic explanations remain the default when `GEMINI_API_KEY` is absent.
- Optional PostgreSQL validation can be enabled with `MIGRATIONLENS_POSTGRES_DSN`, but default validation remains local `sqlglot` parsing.
- PostgreSQL DSNs are masked in the validation audit report; usernames and hosts may be shown, passwords are never written to reports.
- If PostgreSQL validation is requested and the DSN is missing or unusable, scans continue and fixes fall back to `NEEDS_REVIEW`.
