# Showcase Guide

Use this guide to present MigrationLens with consistent evidence from the local app and generated reports.

## Run The Dashboard

Windows PowerShell:

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

macOS/Linux:

```bash
streamlit run app.py
```

## What To Showcase

Primary assets:

- `assets/showcase/dashboard_home.png`
- `assets/showcase/readiness_overview.png`
- `assets/showcase/benchmark_security_schema.png`
- `assets/showcase/findings_table.png`
- `assets/showcase/finding_detail_validated.png`
- `assets/showcase/finding_detail_needs_review.png`
- `assets/showcase/blast_radius_graph.png`
- `assets/showcase/export_panel.png`
- `README.md`
- `reports/migrationlens_report.md`
- `reports/benchmark_latest.md`
- `reports/migrationlens.sarif`
- `reports/visual_asset_audit.md`
- `reports/schema_mapping_audit.md`
- `reports/security_redaction_audit.md`

## Dashboard Walkthrough

Show these sections in order:

1. hero section and process flow using `assets/showcase/dashboard_home.png`
2. KPI row, readiness score, and severity chart using `assets/showcase/readiness_overview.png`
3. validation summary, benchmark evidence, schema impact, and security using `assets/showcase/benchmark_security_schema.png`
4. findings table using `assets/showcase/findings_table.png`
5. one validated finding detail using `assets/showcase/finding_detail_validated.png`
6. one dynamic SQL `NEEDS_REVIEW` finding using `assets/showcase/finding_detail_needs_review.png`
7. blast-radius graph using `assets/showcase/blast_radius_graph.png`
8. export panel using `assets/showcase/export_panel.png`

## Evidence To Mention

- deterministic rule-based scanning
- `37` findings on the Sakila demo app
- readiness score `15.4`
- benchmark recall `100.0%`
- approximate false-positive rate `0.0%`
- benchmark-backed Oracle, MongoDB, Java, Node/TypeScript, and C# deterministic demos
- security release gate pass
- SARIF export for GitHub Code Scanning workflows

## Recommended Showcase Flow

1. Open the dashboard and run the Sakila demo.
2. Start with `assets/showcase/dashboard_home.png` to explain the product shape and pipeline.
3. Use `assets/showcase/readiness_overview.png` to show why the Sakila demo is intentionally low-readiness.
4. Use `assets/showcase/benchmark_security_schema.png` to establish trust: benchmark, schema impact, and security.
5. Use `assets/showcase/findings_table.png` to show the triage surface.
6. Expand one validated finding and one `NEEDS_REVIEW` dynamic SQL finding.
7. Show `assets/showcase/blast_radius_graph.png` to explain impact and blast radius.
8. Use `assets/showcase/export_panel.png` to show the generated artifacts.
9. Open the Markdown report and benchmark report.
10. Switch to Oracle, MongoDB, Java, Node/TypeScript, or C# to show deterministic non-MySQL or non-Python findings without claiming automated migration.
11. Point to the SARIF export and security audit report.
12. Mention the PR comment workflow and SARIF upload path for GitHub.
13. Close with README and release artifacts.
