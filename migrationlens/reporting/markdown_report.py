from __future__ import annotations

from collections import Counter
from pathlib import Path

from migrationlens.models import ScanResult


def write_markdown_report(scan_result: ScanResult, out_dir: str | Path) -> Path:
    out_path = Path(out_dir) / "migrationlens_report.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    findings = sorted(scan_result.findings, key=lambda item: item.risk_score, reverse=True)
    counts = Counter(f.severity.lower() for f in findings)
    top_files = Counter(f.file_path for f in findings).most_common(5)
    readiness = scan_result.readiness

    lines = [
        "# MigrationLens Report",
        "",
        "## Scan Summary",
        "",
        f"- Code path: `{scan_result.code_path}`",
        f"- Files scanned: {scan_result.files_scanned}",
        f"- Touchpoints found: {len(scan_result.touchpoints)}",
        f"- Findings found: {len(findings)}",
        f"- Readiness score: {readiness.score if readiness else 'n/a'}",
        f"- Status: {readiness.status if readiness else 'n/a'}",
        "",
        "## Severity Counts",
        "",
        f"- Critical: {counts['critical']}",
        f"- High: {counts['high']}",
        f"- Medium: {counts['medium']}",
        f"- Low: {counts['low']}",
        "",
        "## Top Risky Files",
        "",
    ]
    if top_files:
        for file_path, count in top_files:
            lines.append(f"- `{file_path}`: {count} findings")
    else:
        lines.append("- No risky files found.")

    if scan_result.security_summary:
        security = scan_result.security_summary
        lines.extend(
            [
                "",
                "## Security Summary",
                "",
                f"- Security redaction enabled: {security.get('security_redaction_enabled', False)}",
                f"- Redaction count: {security.get('redaction_count', 0)}",
                f"- Redaction types: {', '.join(security.get('redaction_types', [])) or 'None'}",
            ]
        )

    if scan_result.llm_summary:
        llm = scan_result.llm_summary
        lines.extend(
            [
                "",
                "## LLM Summary",
                "",
                f"- LLM enabled: {llm.get('llm_enabled', False)}",
                f"- LLM model: {llm.get('llm_model') or 'n/a'}",
                f"- Improved findings: {llm.get('improved_findings', 0)}",
                f"- Fallback used: {llm.get('fallback_used', False)}",
                f"- Redaction count before LLM: {llm.get('redaction_count', 0)}",
            ]
        )

    if scan_result.validation_summary:
        validation = scan_result.validation_summary
        lines.extend(
            [
                "",
                "## Validation Summary",
                "",
                f"- Validation mode: {validation.get('validation_mode', 'n/a')}",
                f"- Requested validation mode: {validation.get('requested_validation_mode', 'n/a')}",
                f"- Validated fixes: {validation.get('validated_count', 0)}",
                f"- Needs review: {validation.get('needs_review_count', 0)}",
                f"- Failed validation: {validation.get('failed_count', 0)}",
                f"- Postgres sandbox available: {validation.get('postgres_sandbox_available', False)}",
                f"- Postgres sandbox used: {validation.get('postgres_sandbox_used', False)}",
                "",
                "### Sandbox Warnings",
                "",
            ]
        )
        warnings = validation.get("sandbox_warnings", [])
        if warnings:
            lines.extend(f"- {warning}" for warning in warnings)
        else:
            lines.append("- None.")

    if scan_result.storage_summary:
        storage = scan_result.storage_summary
        lines.extend(
            [
                "",
                "## Storage Summary",
                "",
                f"- Persist requested: {storage.get('persist_requested', False)}",
                f"- Persist attempted: {storage.get('persist_attempted', False)}",
                f"- Persisted: {storage.get('persisted', False)}",
                f"- DSN configured: {storage.get('dsn_configured', False)}",
                f"- Storage backend: {storage.get('storage_backend', 'postgres')}",
                f"- Scan id: `{storage.get('scan_id') or '<not persisted>'}`",
                f"- pgvector requested: {storage.get('pgvector_requested', False)}",
                f"- pgvector extension available: {storage.get('pgvector_extension_available', 'unknown')}",
                f"- Embeddings table ready: {storage.get('pgvector_embeddings_table_ready', False)}",
                f"- Warning: {storage.get('warning') or 'None.'}",
                f"- Error: {storage.get('error') or 'None.'}",
            ]
        )

    if scan_result.schema_summary:
        schema = scan_result.schema_summary
        risky_features = schema.get("risky_features", {})
        lines.extend(
            [
                "",
                "## Schema Summary",
                "",
                f"- Schema source: {schema.get('schema_source', 'n/a')}",
                f"- Schema file: `{schema.get('source_path') or '<not provided>'}`",
                f"- Live connection success: {schema.get('connection_success', False)}",
                f"- Total tables: {schema.get('tables', 0)}",
                f"- Total columns: {schema.get('columns', 0)}",
                f"- Views: {schema.get('views', 0)}",
                f"- Routines: {schema.get('routines', 0)}",
                "",
                "### Risky MySQL Schema Features",
                "",
            ]
        )
        if risky_features:
            for feature, locations in sorted(risky_features.items()):
                location_text = ", ".join(locations) if locations else "detected"
                lines.append(f"- {feature}: {location_text}")
        else:
            lines.append("- None detected.")

    if scan_result.schema_impact_summary:
        impact = scan_result.schema_impact_summary
        lines.extend(
            [
                "",
                "## Schema Impact Summary",
                "",
                f"- Mapped findings: {impact.get('mapped_findings', 0)}",
                f"- Unmapped findings: {impact.get('unmapped_findings', 0)}",
                "",
                "### Top Touched Tables",
                "",
            ]
        )
        lines.extend(_impact_count_lines(impact.get("top_touched_tables", [])))
        lines.extend(["", "### Top Touched Columns", ""])
        lines.extend(_impact_count_lines(impact.get("top_touched_columns", [])))
        lines.extend(["", "### Touched Routines", ""])
        lines.extend(_impact_count_lines(impact.get("touched_routines", [])))

    lines.extend(
        [
            "",
            "## Findings Table",
            "",
            "| Severity | Rule | File | Line | Category | Risk Score | Validation |",
            "|---|---|---|---:|---|---:|---|",
        ]
    )
    for finding in findings:
        lines.append(
            f"| {finding.severity} | {finding.rule_id} | `{finding.file_path}` | {finding.line_number} | "
            f"{finding.category} | {finding.risk_score} | {finding.validation_status} |"
        )

    lines.extend(["", "## Detailed Findings", ""])
    for finding in findings:
        lines.extend(
            [
                f"### {finding.rule_id} - {finding.category}",
                "",
                f"- Location: `{finding.file_path}:{finding.line_number}`",
                f"- Function: `{finding.function_name or '<module>'}`",
                f"- Severity: {finding.severity}",
                f"- Risk level: {finding.risk_level}",
                f"- Risk score: {finding.risk_score}",
                f"- Validation: {finding.validation_status}",
                f"- Touched tables: {', '.join(finding.touched_tables) if finding.touched_tables else 'None'}",
                f"- Touched columns: {', '.join(finding.touched_columns) if finding.touched_columns else 'None'}",
                f"- Touched routines: {', '.join(finding.touched_routines) if finding.touched_routines else 'None'}",
                "",
                "**Risky pattern**",
                "",
                "```sql",
                finding.pattern_text,
                "```",
                "",
                "**Explanation**",
                "",
                finding.explanation,
                "",
                "**Suggested PostgreSQL fix**",
                "",
                "```sql",
                finding.suggested_fix,
                "```",
                "",
            ]
        )

    lines.extend(
        [
            "## Limitations",
            "",
            "- This MVP scans Python application code with deterministic AST and text rules.",
            "- It does not execute queries against live MySQL or PostgreSQL by default.",
            "- Dynamic SQL is flagged for review because runtime values can change the final query.",
            "- Rule coverage focuses on the demo-ready MySQL-to-PostgreSQL risk catalog.",
            "",
        ]
    )
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def _impact_count_lines(items: object) -> list[str]:
    if not items:
        return ["- None."]
    return [f"- `{item['name']}`: {item['count']}" for item in items]  # type: ignore[index]
