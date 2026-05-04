from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Sequence
from urllib.parse import urlsplit

import sqlglot

from migrationlens.models import Finding, ValidationResult
from migrationlens.schema.models import ColumnSchema, SchemaCatalog


VALIDATION_MODES = {"sqlglot", "postgres", "auto"}

NEEDS_REVIEW_RULES = {
    "DYNAMIC_SQL_001",
    "MYSQL_PROC_001",
    "MYSQL_PROC_002",
    "MYSQL_ORM_SQLA_002",
    "MYSQL_ORM_SQLA_003",
    "MYSQL_ORM_SQLA_004",
    "MYSQL_TABLE_001",
    "MYSQL_TABLE_002",
    "MYSQL_TYPE_001",
    "MYSQL_TYPE_002",
    "MYSQL_TYPE_003",
}
KNOWN_SAFE_REVIEW_RULES = {
    "MYSQL_ORM_SQLA_001",
    "MYSQL_IDENT_001",
    "MYSQL_CASE_001",
    "MYSQL_PAGINATION_002",
}
NON_MYSQL_REVIEW_DIALECTS = {"oracle", "mongodb", "java", "node", "csharp"}


@dataclass
class ValidationRunState:
    requested_mode: str = "sqlglot"
    effective_mode: str = "sqlglot"
    postgres_dsn_configured: bool = False
    postgres_sandbox_available: bool = False
    postgres_sandbox_used: bool = False
    prepare_success_count: int = 0
    explain_success_count: int = 0
    warnings: List[str] = field(default_factory=list)


def validate_fix(
    finding: Finding,
    mode: str = "sqlglot",
    schema_catalog: Optional[SchemaCatalog] = None,
    state: Optional[ValidationRunState] = None,
) -> ValidationResult:
    normalized_mode = _normalize_mode(mode)
    state = state or _new_state(normalized_mode)

    if finding.rule_id in NEEDS_REVIEW_RULES:
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Manual migration review required for this fix type.",
            mode=state.effective_mode,
            postgres_sandbox_available=state.postgres_sandbox_available,
            postgres_sandbox_used=state.postgres_sandbox_used,
        )
    if finding.rule_id == "MYSQL_CONN_001":
        if finding.suggested_fix.startswith("postgresql+") and "://" in finding.suggested_fix:
            return ValidationResult(
                status="VALIDATED",
                message="Suggested connection URL uses a PostgreSQL SQLAlchemy driver format.",
                mode=state.effective_mode,
                postgres_sandbox_available=state.postgres_sandbox_available,
                postgres_sandbox_used=state.postgres_sandbox_used,
            )
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Connection URL fix needs manual review.",
            mode=state.effective_mode,
            postgres_sandbox_available=state.postgres_sandbox_available,
            postgres_sandbox_used=state.postgres_sandbox_used,
        )

    if state.effective_mode == "postgres":
        return _validate_postgres_fix(finding, schema_catalog, state)
    return _validate_sqlglot_fix(finding, state)


def validate_findings(
    findings: list[Finding],
    mode: str = "sqlglot",
    schema_catalog: Optional[SchemaCatalog] = None,
) -> list[Finding]:
    validate_findings_with_summary(findings, mode=mode, schema_catalog=schema_catalog)
    return findings


def validate_findings_with_summary(
    findings: list[Finding],
    mode: str = "sqlglot",
    schema_catalog: Optional[SchemaCatalog] = None,
) -> tuple[list[Finding], dict]:
    state = _new_state(_normalize_mode(mode))
    results: List[ValidationResult] = []
    for finding in findings:
        result = validate_fix(finding, mode=mode, schema_catalog=schema_catalog, state=state)
        finding.validation_status = result.status
        finding.metadata["validation_mode"] = state.effective_mode
        finding.metadata["validation_message"] = result.message
        results.append(result)
    summary = build_validation_summary(findings, state, results)
    return findings, summary


def build_validation_summary(
    findings: Sequence[Finding],
    state: ValidationRunState,
    results: Sequence[ValidationResult],
) -> dict:
    warnings = _dedupe([*state.warnings, *(warning for result in results for warning in result.warnings)])
    return {
        "validation_mode": state.effective_mode,
        "requested_validation_mode": state.requested_mode,
        "validated_count": sum(1 for finding in findings if finding.validation_status == "VALIDATED"),
        "needs_review_count": sum(1 for finding in findings if finding.validation_status == "NEEDS_REVIEW"),
        "failed_count": sum(1 for finding in findings if finding.validation_status == "FAILED_VALIDATION"),
        "postgres_dsn_configured": state.postgres_dsn_configured,
        "postgres_dsn_masked": mask_postgres_dsn(os.getenv("MIGRATIONLENS_POSTGRES_DSN", "")),
        "postgres_sandbox_available": state.postgres_sandbox_available,
        "postgres_sandbox_used": state.postgres_sandbox_used,
        "prepare_success_count": state.prepare_success_count,
        "explain_success_count": state.explain_success_count,
        "sandbox_warnings": warnings,
    }


def write_postgres_validation_audit(validation_summary: dict, out_dir: str | Path = "reports") -> Path:
    out_path = Path(out_dir) / "postgres_validation_audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# PostgreSQL Validation Audit",
        "",
        f"- Mode used: {validation_summary.get('validation_mode', 'n/a')}",
        f"- Requested mode: {validation_summary.get('requested_validation_mode', 'n/a')}",
        f"- DSN configured: {validation_summary.get('postgres_dsn_configured', False)}",
        f"- DSN masked: `{validation_summary.get('postgres_dsn_masked') or '<not configured>'}`",
        f"- Fixes validated: {validation_summary.get('validated_count', 0)}",
        f"- Needs review: {validation_summary.get('needs_review_count', 0)}",
        f"- Failed validation: {validation_summary.get('failed_count', 0)}",
        f"- Postgres sandbox available: {validation_summary.get('postgres_sandbox_available', False)}",
        f"- Postgres sandbox used: {validation_summary.get('postgres_sandbox_used', False)}",
        f"- PREPARE successes: {validation_summary.get('prepare_success_count', 0)}",
        f"- EXPLAIN successes: {validation_summary.get('explain_success_count', 0)}",
        "",
        "## Warnings",
        "",
    ]
    warnings = validation_summary.get("sandbox_warnings", [])
    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("- None.")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def mask_postgres_dsn(dsn: str) -> str:
    if not dsn:
        return ""
    try:
        parts = urlsplit(dsn)
    except Exception:
        return "<invalid dsn>"
    user = parts.username or ""
    host = parts.hostname or ""
    port = f":{parts.port}" if parts.port else ""
    database = parts.path or ""
    auth = f"{user}:***@" if user else ""
    return f"{parts.scheme}://{auth}{host}{port}{database}"


def _validate_sqlglot_fix(finding: Finding, state: ValidationRunState) -> ValidationResult:
    candidates = _candidate_sql_strings(finding)
    for candidate in candidates:
        try:
            sqlglot.parse_one(candidate, read="postgres")
            return ValidationResult(
                status="VALIDATED",
                message="Suggested fix parses as PostgreSQL SQL.",
                mode=state.effective_mode,
                postgres_sandbox_available=state.postgres_sandbox_available,
                postgres_sandbox_used=state.postgres_sandbox_used,
            )
        except Exception:
            continue
    if finding.rule_id in KNOWN_SAFE_REVIEW_RULES:
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Known fix template needs review outside SQL fragment parsing.",
            mode=state.effective_mode,
            postgres_sandbox_available=state.postgres_sandbox_available,
            postgres_sandbox_used=state.postgres_sandbox_used,
        )
    if str(finding.metadata.get("source_dialect", "")).lower() in NON_MYSQL_REVIEW_DIALECTS:
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Dialect-specific fix template needs review outside SQL fragment parsing.",
            mode=state.effective_mode,
            postgres_sandbox_available=state.postgres_sandbox_available,
            postgres_sandbox_used=state.postgres_sandbox_used,
        )
    return ValidationResult(
        status="FAILED_VALIDATION",
        message="Suggested fix did not parse as PostgreSQL SQL.",
        mode=state.effective_mode,
        postgres_sandbox_available=state.postgres_sandbox_available,
        postgres_sandbox_used=state.postgres_sandbox_used,
    )


def _validate_postgres_fix(
    finding: Finding,
    schema_catalog: Optional[SchemaCatalog],
    state: ValidationRunState,
) -> ValidationResult:
    parse_result = _validate_sqlglot_fix(finding, state)
    if parse_result.status == "FAILED_VALIDATION":
        return parse_result
    if parse_result.status == "NEEDS_REVIEW":
        return parse_result
    dsn = os.getenv("MIGRATIONLENS_POSTGRES_DSN", "")
    if not dsn:
        warning = "MIGRATIONLENS_POSTGRES_DSN is not configured; PostgreSQL sandbox validation was not used."
        _add_warning(state, warning)
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Suggested fix parses with sqlglot, but PostgreSQL sandbox is unavailable.",
            mode=state.effective_mode,
            postgres_sandbox_available=False,
            postgres_sandbox_used=False,
            warnings=[warning],
        )
    if schema_catalog is None:
        warning = "Schema catalog is unavailable; PostgreSQL sandbox cannot create shadow tables."
        _add_warning(state, warning)
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Suggested fix parses with sqlglot, but schema context is unavailable for sandbox validation.",
            mode=state.effective_mode,
            postgres_sandbox_available=False,
            postgres_sandbox_used=False,
            warnings=[warning],
        )

    try:
        import psycopg2
    except Exception as exc:  # noqa: BLE001 - optional dependency path.
        warning = f"psycopg2 is unavailable; PostgreSQL sandbox validation skipped: {exc}"
        _add_warning(state, warning)
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Suggested fix parses with sqlglot, but psycopg2 is unavailable.",
            mode=state.effective_mode,
            postgres_sandbox_available=False,
            postgres_sandbox_used=False,
            warnings=[warning],
        )

    candidates = _candidate_sql_strings(finding, include_table_from=True)
    try:
        with psycopg2.connect(dsn, connect_timeout=3) as conn:
            conn.autocommit = False
            with conn.cursor() as cursor:
                cursor.execute("SET LOCAL statement_timeout = '3000ms'")
                _create_shadow_schema(cursor, schema_catalog)
                for candidate in candidates:
                    if not _sandbox_candidate_allowed(candidate):
                        continue
                    probe = _postgres_probe(cursor, candidate)
                    if probe["prepare"] or probe["explain"]:
                        conn.rollback()
                        state.postgres_sandbox_available = True
                        state.postgres_sandbox_used = True
                        if probe["prepare"]:
                            state.prepare_success_count += 1
                        if probe["explain"]:
                            state.explain_success_count += 1
                        return ValidationResult(
                            status="VALIDATED",
                            message="Suggested fix parses with sqlglot and validates in PostgreSQL sandbox.",
                            mode=state.effective_mode,
                            postgres_sandbox_available=True,
                            postgres_sandbox_used=True,
                        )
            conn.rollback()
    except Exception as exc:  # noqa: BLE001 - sandbox must fail safely.
        warning = f"PostgreSQL sandbox validation unavailable: {_clean_error(exc)}"
        _add_warning(state, warning)
        return ValidationResult(
            status="NEEDS_REVIEW",
            message="Suggested fix parses with sqlglot, but PostgreSQL sandbox could not prove it.",
            mode=state.effective_mode,
            postgres_sandbox_available=False,
            postgres_sandbox_used=state.postgres_sandbox_used,
            warnings=[warning],
        )

    warning = "PostgreSQL sandbox could not prove this fix with PREPARE/EXPLAIN."
    _add_warning(state, warning)
    return ValidationResult(
        status="NEEDS_REVIEW",
        message="Suggested fix parses with sqlglot, but PostgreSQL sandbox could not prove it.",
        mode=state.effective_mode,
        postgres_sandbox_available=state.postgres_sandbox_available,
        postgres_sandbox_used=state.postgres_sandbox_used,
        warnings=[warning],
    )


def _candidate_sql_strings(finding: Finding, include_table_from: bool = False) -> list[str]:
    fix = finding.suggested_fix.strip()
    candidates = [fix]
    if re.match(r"^LIMIT\b", fix, re.IGNORECASE):
        candidates.append(f"SELECT * FROM t {fix}")
    if not re.match(r"^(SELECT|INSERT|UPDATE|DELETE|WITH|CREATE|ALTER|DROP|EXPLAIN)\b", fix, re.IGNORECASE):
        candidates.append(f"SELECT {fix}")
    if include_table_from:
        candidates.extend(_with_shadow_from(candidate, finding.touched_tables) for candidate in list(candidates))
    return _dedupe(candidates)


def _with_shadow_from(candidate: str, touched_tables: Sequence[str]) -> str:
    if not touched_tables or not re.match(r"^\s*SELECT\b", candidate, re.IGNORECASE):
        return candidate
    if re.search(r"\bFROM\b", candidate, re.IGNORECASE):
        return candidate
    from_clause = ", ".join(f'{_quote_ident(table)} AS {_safe_alias(table)}' for table in touched_tables[:3])
    return f"{candidate} FROM {from_clause}"


def _sandbox_candidate_allowed(candidate: str) -> bool:
    if ";" in candidate.strip().rstrip(";"):
        return False
    return bool(re.match(r"^\s*(SELECT|WITH)\b", candidate, re.IGNORECASE))


def _postgres_probe(cursor, candidate: str) -> dict[str, bool]:
    result = {"prepare": False, "explain": False}
    cursor.execute("SAVEPOINT migrationlens_validate")
    try:
        cursor.execute(_prepare_statement(candidate))
        result["prepare"] = True
    except Exception:
        cursor.execute("ROLLBACK TO SAVEPOINT migrationlens_validate")
        cursor.execute("RELEASE SAVEPOINT migrationlens_validate")
    else:
        cursor.execute("RELEASE SAVEPOINT migrationlens_validate")
        return result

    cursor.execute("SAVEPOINT migrationlens_validate")
    try:
        cursor.execute(f"EXPLAIN {candidate}")
        result["explain"] = True
    except Exception:
        cursor.execute("ROLLBACK TO SAVEPOINT migrationlens_validate")
        cursor.execute("RELEASE SAVEPOINT migrationlens_validate")
    else:
        cursor.execute("RELEASE SAVEPOINT migrationlens_validate")
        return result
    return result


def _prepare_statement(candidate: str) -> str:
    name = "migrationlens_validate_stmt"
    return f"PREPARE {name} AS {candidate}"


def _create_shadow_schema(cursor, catalog: SchemaCatalog) -> None:
    for table in catalog.tables:
        columns = ", ".join(
            f"{_quote_ident(column.name)} {_postgres_type(column)}" for column in table.columns
        )
        if not columns:
            columns = "_migrationlens_dummy integer"
        cursor.execute(f"CREATE TEMP TABLE IF NOT EXISTS {_quote_ident(table.name)} ({columns}) ON COMMIT DROP")


def _postgres_type(column: ColumnSchema) -> str:
    data_type = column.data_type.upper()
    if data_type.startswith("TINYINT(1)"):
        return "boolean"
    if data_type.startswith(("INT", "INTEGER")):
        return "integer"
    if data_type.startswith("BIGINT"):
        return "bigint"
    if data_type.startswith(("VARCHAR", "TEXT", "MEDIUMTEXT", "LONGTEXT", "CHAR")):
        return "text"
    if data_type.startswith("JSON"):
        return "jsonb"
    if data_type.startswith("DATETIME") or data_type.startswith("TIMESTAMP"):
        return "timestamp"
    if data_type.startswith(("DECIMAL", "NUMERIC")):
        return "numeric"
    if data_type.startswith("ENUM"):
        return "text"
    if data_type.startswith(("DATE", "TIME")):
        return data_type.lower().split("(", 1)[0]
    return "text"


def _new_state(mode: str) -> ValidationRunState:
    dsn = os.getenv("MIGRATIONLENS_POSTGRES_DSN", "")
    effective = "postgres" if mode == "postgres" or (mode == "auto" and bool(dsn)) else "sqlglot"
    state = ValidationRunState(
        requested_mode=mode,
        effective_mode=effective,
        postgres_dsn_configured=bool(dsn),
    )
    if mode == "postgres" and not dsn:
        _add_warning(state, "MIGRATIONLENS_POSTGRES_DSN is not configured; PostgreSQL sandbox validation will not run.")
    if mode == "auto" and not dsn:
        _add_warning(state, "MIGRATIONLENS_POSTGRES_DSN is not configured; auto validation used sqlglot mode.")
    return state


def _normalize_mode(mode: str) -> str:
    normalized = (mode or "sqlglot").lower()
    if normalized not in VALIDATION_MODES:
        raise ValueError(f"Unsupported validation mode: {mode}. Expected one of: {', '.join(sorted(VALIDATION_MODES))}")
    return normalized


def _quote_ident(identifier: str) -> str:
    escaped = identifier.replace('"', '""')
    return f'"{escaped}"'


def _safe_alias(identifier: str) -> str:
    alias = re.sub(r"\W+", "_", identifier)
    if not alias or alias[0].isdigit():
        alias = f"t_{alias}"
    return alias


def _add_warning(state: ValidationRunState, warning: str) -> None:
    clean = _clean_error(warning)
    if clean not in state.warnings:
        state.warnings.append(clean)


def _clean_error(error: object) -> str:
    text = str(error).replace("\n", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:300]


def _dedupe(values: Iterable[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result
