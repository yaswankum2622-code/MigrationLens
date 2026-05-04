from __future__ import annotations

from collections import Counter
import os
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from migrationlens.graph.blast_radius import build_blast_radius_graph
from migrationlens.llm.explainer import explain_many
from migrationlens.mapping.schema_mapper import apply_schema_mapping, write_schema_mapping_audit
from migrationlens.models import ScanResult
from migrationlens.parsing.code_parser import parse_python_file
from migrationlens.parsing.dynamic_sql_tracer import trace_dynamic_sql
from migrationlens.parsing.repo_walker import find_code_files
from migrationlens.parsing.text_parser import detect_text_dialect, parse_text_file
from migrationlens.reporting.json_report import write_json_report
from migrationlens.reporting.markdown_report import write_markdown_report
from migrationlens.reporting.sarif_exporter import write_sarif_report
from migrationlens.rules.engine import RuleEngine
from migrationlens.scoring.readiness_score import compute_readiness_score
from migrationlens.scoring.risk_scorer import RiskScorer
from migrationlens.security.redactor import apply_redaction_to_scan_result
from migrationlens.schema.mysql_ddl_reader import read_mysql_ddl, write_schema_reader_audit
from migrationlens.schema.mysql_live_reader import (
    read_mysql_live_schema,
    write_mysql_live_reader_audit,
)
from migrationlens.storage.postgres_store import (
    persist_scan_result,
    write_pgvector_audit,
    write_storage_audit,
)
from migrationlens.validation.sql_validator import (
    validate_findings_with_summary,
    write_postgres_validation_audit,
)

console = Console()


def run_scan(
    code_path: str | Path,
    out_dir: str | Path = "reports",
    schema_file: str | Path | None = None,
    mysql_dsn: str | None = None,
    schema_source: str = "auto",
    validation_mode: str = "sqlglot",
    persist: bool = False,
    enable_pgvector: bool = False,
) -> ScanResult:
    code_path = Path(code_path)
    out_dir = Path(out_dir)
    if not code_path.exists():
        raise ValueError(f"Code path does not exist: {code_path}")
    schema_summary = {}
    schema_audit_path = None
    mysql_live_audit_path = None
    schema_mapping_audit_path = None
    postgres_validation_audit_path = None
    storage_audit_path = None
    pgvector_audit_path = None
    schema_catalog = None
    selected_schema_source = _select_schema_source(schema_file, mysql_dsn, schema_source)
    if selected_schema_source == "ddl" and schema_file:
        schema_path = Path(schema_file)
        if not schema_path.exists():
            raise ValueError(f"Schema file does not exist: {schema_path}")
        schema_catalog = read_mysql_ddl(schema_path)
        schema_summary = schema_catalog.summary()
        schema_audit_path = write_schema_reader_audit(schema_catalog, out_dir)
    elif selected_schema_source == "live":
        schema_catalog = read_mysql_live_schema(mysql_dsn)
        schema_summary = schema_catalog.summary()
        mysql_live_audit_path = write_mysql_live_reader_audit(schema_catalog, out_dir)

    files = find_code_files(code_path)

    touchpoints = []
    for file_path in files:
        if file_path.suffix.lower() == ".py":
            touchpoints.extend(parse_python_file(file_path))
            touchpoints.extend(trace_dynamic_sql(file_path))
            if detect_text_dialect(file_path) in {"oracle", "mongodb"}:
                touchpoints.extend(parse_text_file(file_path))
        else:
            touchpoints.extend(parse_text_file(file_path))

    engine = RuleEngine()
    findings = engine.match(touchpoints)
    findings = deduplicate_findings(findings)
    findings = RiskScorer().score_many(findings)
    findings = deduplicate_findings(findings)
    findings = explain_many(findings)
    llm_summary = _build_llm_summary(findings)

    scan_result = ScanResult(
        code_path=str(code_path),
        files_scanned=len(files),
        schema_summary=schema_summary,
        llm_summary=llm_summary,
        touchpoints=touchpoints,
        findings=findings,
    )
    if schema_catalog is not None:
        mappings = apply_schema_mapping(scan_result, schema_catalog)
        schema_mapping_audit_path = write_schema_mapping_audit(mappings, out_dir)
    findings, validation_summary = validate_findings_with_summary(
        scan_result.findings,
        mode=validation_mode,
        schema_catalog=schema_catalog,
    )
    scan_result.findings = findings
    scan_result.validation_summary = validation_summary
    postgres_validation_audit_path = write_postgres_validation_audit(validation_summary, out_dir)
    scan_result.readiness = compute_readiness_score(findings)
    nodes, edges = build_blast_radius_graph(scan_result)
    scan_result.graph_nodes = nodes
    scan_result.graph_edges = edges
    scan_result = apply_redaction_to_scan_result(scan_result)
    if persist:
        scan_result.storage_summary = persist_scan_result(scan_result, enable_pgvector=enable_pgvector)
        storage_audit_path = write_storage_audit(scan_result.storage_summary, out_dir)
        pgvector_audit_path = write_pgvector_audit(scan_result.storage_summary, out_dir)
    elif enable_pgvector:
        ignored_warning = "pgvector ignored: enable --persist to prepare optional pgvector schema."
        scan_result.storage_summary = {
            "persist_requested": False,
            "persist_attempted": False,
            "persisted": False,
            "pgvector_requested": True,
            "pgvector_extension_available": "skipped",
            "pgvector_embeddings_table_ready": False,
            "pgvector_warnings": [ignored_warning],
            "warning": ignored_warning,
        }
        pgvector_audit_path = write_pgvector_audit(scan_result.storage_summary, out_dir)

    markdown_path = write_markdown_report(scan_result, out_dir)
    json_path = write_json_report(scan_result, out_dir)
    sarif_path = write_sarif_report(scan_result, out_dir)
    scan_result.report_paths = {
        "markdown": str(markdown_path),
        "json": str(json_path),
        "sarif": str(sarif_path),
    }
    if schema_audit_path:
        scan_result.report_paths["schema_audit"] = str(schema_audit_path)
    if mysql_live_audit_path:
        scan_result.report_paths["mysql_live_reader_audit"] = str(mysql_live_audit_path)
    if schema_mapping_audit_path:
        scan_result.report_paths["schema_mapping_audit"] = str(schema_mapping_audit_path)
    if postgres_validation_audit_path:
        scan_result.report_paths["postgres_validation_audit"] = str(postgres_validation_audit_path)
    if storage_audit_path:
        scan_result.report_paths["storage_audit"] = str(storage_audit_path)
    if pgvector_audit_path:
        scan_result.report_paths["pgvector_audit"] = str(pgvector_audit_path)
    write_json_report(scan_result, out_dir)
    return scan_result


def _select_schema_source(
    schema_file: str | Path | None,
    mysql_dsn: str | None,
    schema_source: str,
) -> str | None:
    normalized = (schema_source or "auto").lower()
    if normalized not in {"auto", "ddl", "live"}:
        raise ValueError("schema_source must be one of: auto, ddl, live")
    if normalized == "ddl":
        return "ddl" if schema_file else None
    if normalized == "live":
        return "live"
    if schema_file:
        return "ddl"
    if mysql_dsn or os.getenv("MIGRATIONLENS_MYSQL_DSN"):
        return "live"
    return None


def deduplicate_findings(findings):
    deduped = []
    seen = set()
    for finding in findings:
        key = (
            finding.rule_id,
            finding.file_path,
            finding.line_number or 1,
            finding.pattern_text.strip(),
        )
        if key in seen:
            continue
        seen.add(key)
        if not finding.line_number or finding.line_number < 1:
            finding.line_number = 1
            finding.confidence = min(finding.confidence, 0.5)
        deduped.append(finding)
    return deduped


def _build_llm_summary(findings) -> dict:
    enabled = any(bool(finding.metadata.get("llm_enabled")) for finding in findings)
    models = sorted(
        {
            str(finding.metadata.get("llm_model"))
            for finding in findings
            if finding.metadata.get("llm_model")
        }
    )
    fallback_count = sum(1 for finding in findings if finding.metadata.get("llm_fallback_used"))
    improved_count = sum(
        1
        for finding in findings
        if finding.metadata.get("llm_enabled") and not finding.metadata.get("llm_fallback_used", True)
    )
    redaction_count = sum(int(finding.metadata.get("llm_redaction_count") or 0) for finding in findings)
    return {
        "llm_enabled": enabled,
        "llm_model": models[0] if models else None,
        "improved_findings": improved_count,
        "fallback_used": fallback_count > 0,
        "fallback_count": fallback_count,
        "redaction_count": redaction_count,
    }


@click.group()
def cli() -> None:
    """MigrationLens command line interface."""


@cli.command()
@click.option("--code-path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--schema-file", default=None, type=click.Path(exists=True, path_type=Path))
@click.option("--mysql-dsn", default=None, help="Optional live MySQL DSN. If omitted, MIGRATIONLENS_MYSQL_DSN is used.")
@click.option(
    "--schema-source",
    default="auto",
    type=click.Choice(["ddl", "live", "auto"], case_sensitive=False),
    show_default=True,
)
@click.option("--out-dir", default=Path("reports"), type=click.Path(path_type=Path))
@click.option(
    "--validation-mode",
    default="sqlglot",
    type=click.Choice(["sqlglot", "postgres", "auto"], case_sensitive=False),
    show_default=True,
)
@click.option("--persist", is_flag=True, help="Persist redacted scan data to PostgreSQL when MIGRATIONLENS_POSTGRES_DSN is configured.")
@click.option("--enable-pgvector", is_flag=True, help="Optionally prepare pgvector-ready storage schema when used with --persist.")
def scan(
    code_path: Path,
    schema_file: Path | None,
    mysql_dsn: str | None,
    schema_source: str,
    out_dir: Path,
    validation_mode: str,
    persist: bool,
    enable_pgvector: bool,
) -> None:
    """Scan application code for PostgreSQL migration risks."""
    try:
        result = run_scan(
            code_path,
            out_dir,
            schema_file=schema_file,
            mysql_dsn=mysql_dsn,
            schema_source=schema_source,
            validation_mode=validation_mode,
            persist=persist,
            enable_pgvector=enable_pgvector,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
    _print_summary(result)


def _print_summary(result: ScanResult) -> None:
    counts = Counter(f.severity.lower() for f in result.findings)
    table = Table(title="MigrationLens Scan Summary")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Files scanned", str(result.files_scanned))
    table.add_row("Touchpoints found", str(len(result.touchpoints)))
    table.add_row("Findings found", str(len(result.findings)))
    table.add_row("Critical", str(counts["critical"]))
    table.add_row("High", str(counts["high"]))
    table.add_row("Medium", str(counts["medium"]))
    table.add_row("Low", str(counts["low"]))
    table.add_row("Readiness score", str(result.readiness.score if result.readiness else "n/a"))
    table.add_row("Readiness status", result.readiness.status if result.readiness else "n/a")
    if result.schema_summary:
        table.add_row("Schema source", str(result.schema_summary.get("schema_source", "n/a")))
        table.add_row("Schema tables", str(result.schema_summary.get("tables", "n/a")))
        table.add_row("Schema columns", str(result.schema_summary.get("columns", "n/a")))
        table.add_row("Schema views", str(result.schema_summary.get("views", "n/a")))
        table.add_row("Schema routines", str(result.schema_summary.get("routines", "n/a")))
        if result.schema_summary.get("schema_source") == "live":
            table.add_row("Live MySQL connected", str(result.schema_summary.get("connection_success", False)))
    if result.schema_impact_summary:
        table.add_row("Mapped findings", str(result.schema_impact_summary.get("mapped_findings", "n/a")))
    if result.validation_summary:
        table.add_row("Validation mode", str(result.validation_summary.get("validation_mode", "n/a")))
        table.add_row("Validated fixes", str(result.validation_summary.get("validated_count", "n/a")))
        table.add_row("Needs review", str(result.validation_summary.get("needs_review_count", "n/a")))
        table.add_row("Failed validation", str(result.validation_summary.get("failed_count", "n/a")))
        table.add_row(
            "Postgres sandbox used",
            str(result.validation_summary.get("postgres_sandbox_used", False)),
        )
    if result.storage_summary:
        table.add_row("Persistence requested", str(result.storage_summary.get("persist_requested", False)))
        table.add_row("Persistence attempted", str(result.storage_summary.get("persist_attempted", False)))
        table.add_row("Persisted", str(result.storage_summary.get("persisted", False)))
        if "pgvector_requested" in result.storage_summary:
            table.add_row("pgvector requested", str(result.storage_summary.get("pgvector_requested", False)))
    console.print(table)
    for warning in result.validation_summary.get("sandbox_warnings", []) if result.validation_summary else []:
        console.print(f"Validation warning: {warning}")
    for warning in result.schema_summary.get("warnings", []) if result.schema_summary else []:
        console.print(f"Schema warning: {warning}")
    if result.storage_summary.get("warning"):
        console.print(f"Persistence warning: {result.storage_summary['warning']}")
    for warning in result.storage_summary.get("pgvector_warnings", []) if result.storage_summary else []:
        console.print(f"pgvector warning: {warning}")
    console.print("Reports:")
    for name, path in result.report_paths.items():
        console.print(f"  {name}: {path}")


if __name__ == "__main__":
    cli()
