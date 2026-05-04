from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any

from migrationlens.models import ScanResult, model_to_dict
from migrationlens.validation.sql_validator import mask_postgres_dsn


SCHEMA_SQL_PATH = Path(__file__).with_name("schema.sql")
PGVECTOR_START = "-- PGVECTOR_OPTIONAL_START"
PGVECTOR_END = "-- PGVECTOR_OPTIONAL_END"


def persist_scan_result(scan_result: ScanResult, enable_pgvector: bool = False) -> dict[str, Any]:
    summary = {
        "persist_requested": True,
        "persist_attempted": False,
        "persisted": False,
        "dsn_configured": False,
        "dsn_masked": "",
        "storage_backend": "postgres",
        "schema_sql_path": str(SCHEMA_SQL_PATH),
        "scan_id": None,
        "warning": "",
        "error": "",
        "records": {},
        "pgvector_requested": bool(enable_pgvector),
        "pgvector_extension_available": "unknown",
        "pgvector_embeddings_table_ready": False,
        "pgvector_warnings": [],
    }
    dsn = os.getenv("MIGRATIONLENS_POSTGRES_DSN", "")
    summary["dsn_configured"] = bool(dsn)
    summary["dsn_masked"] = mask_postgres_dsn(dsn)
    if not dsn:
        summary["warning"] = "MIGRATIONLENS_POSTGRES_DSN is not configured; persistence was skipped."
        if enable_pgvector:
            summary["pgvector_extension_available"] = "skipped"
            summary["pgvector_warnings"] = ["pgvector setup was skipped because MIGRATIONLENS_POSTGRES_DSN is not configured."]
        return summary

    try:
        import psycopg2
        from psycopg2.extras import Json
    except Exception as exc:  # noqa: BLE001
        summary["warning"] = f"psycopg2 is unavailable; persistence was skipped: {exc}"
        return summary

    payload = serialize_scan_result(scan_result)
    summary["persist_attempted"] = True
    scan_id = str(uuid.uuid4())
    summary["scan_id"] = scan_id
    try:
        with psycopg2.connect(dsn, connect_timeout=3) as conn:
            with conn.cursor() as cursor:
                cursor.execute(_base_schema_sql())
                pgvector_state = ensure_pgvector_schema(cursor, enable_pgvector=enable_pgvector)
                summary["pgvector_requested"] = pgvector_state["pgvector_requested"]
                summary["pgvector_extension_available"] = pgvector_state["pgvector_extension_available"]
                summary["pgvector_embeddings_table_ready"] = pgvector_state["pgvector_embeddings_table_ready"]
                summary["pgvector_warnings"] = pgvector_state["pgvector_warnings"]
                _insert_scan(cursor, scan_id, scan_result, payload, Json)
                file_ids, function_ids = _insert_files_and_functions(cursor, scan_id, scan_result, Json)
                _insert_touchpoints(cursor, scan_id, scan_result, file_ids, function_ids, Json)
                _insert_schema_objects(cursor, scan_id, scan_result, Json)
                _upsert_rules(cursor, scan_result, Json)
                finding_ids = _insert_findings(cursor, scan_id, scan_result, file_ids, function_ids, Json)
                _insert_fix_suggestions(cursor, scan_result, finding_ids)
                _insert_fix_validations(cursor, scan_result, finding_ids, Json)
                _insert_blast_radius_edges(cursor, scan_id, scan_result)
            conn.commit()
        summary["persisted"] = True
        summary["records"] = {
            "files": len(file_ids),
            "functions": len(function_ids),
            "touchpoints": len(scan_result.touchpoints),
            "schema_objects": _schema_object_count(scan_result),
            "rules": len({finding.rule_id for finding in scan_result.findings}),
            "findings": len(scan_result.findings),
            "fix_suggestions": len(scan_result.findings),
            "fix_validations": len(scan_result.findings),
            "blast_radius_edges": len(scan_result.graph_edges),
            "embeddings": 0,
        }
        return summary
    except Exception as exc:  # noqa: BLE001
        summary["error"] = _clean_error(exc)
        summary["warning"] = "Persistence failed; scan completed without storing results."
        return summary


def detect_pgvector_available(cursor) -> bool:
    cursor.execute("SELECT 1 FROM pg_available_extensions WHERE name = 'vector'")
    return cursor.fetchone() is not None


def ensure_pgvector_schema(cursor, enable_pgvector: bool = False) -> dict[str, Any]:
    state = {
        "pgvector_requested": bool(enable_pgvector),
        "pgvector_extension_available": "unknown",
        "pgvector_embeddings_table_ready": False,
        "pgvector_warnings": [],
    }
    if not enable_pgvector:
        return state
    try:
        available = detect_pgvector_available(cursor)
        state["pgvector_extension_available"] = available
        if not available:
            state["pgvector_warnings"].append("pgvector extension is not available on the target PostgreSQL instance.")
            return state
        cursor.execute(_pgvector_schema_sql())
        state["pgvector_embeddings_table_ready"] = True
        return state
    except Exception as exc:  # noqa: BLE001
        state["pgvector_extension_available"] = "unknown"
        state["pgvector_warnings"].append(f"pgvector setup failed: {_clean_error(exc)}")
        return state


def save_embedding_record(
    cursor,
    *,
    entity_type: str,
    entity_id: str,
    content_hash: str,
    model: str,
    metadata: dict[str, Any] | None = None,
    scan_id: str | None = None,
    embedding: Any = None,
) -> str:
    try:
        from psycopg2.extras import Json
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"psycopg2 extras unavailable: {exc}") from exc
    embedding_id = str(uuid.uuid4())
    cursor.execute(
        """
        INSERT INTO migrationlens_meta.embeddings (
            embedding_id, scan_id, entity_type, entity_id, content_hash, embedding, model, metadata
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (embedding_id, scan_id, entity_type, entity_id, content_hash, embedding, model, Json(metadata or {})),
    )
    return embedding_id


def serialize_scan_result(scan_result: ScanResult) -> dict[str, Any]:
    return model_to_dict(scan_result)


def write_storage_audit(storage_summary: dict[str, Any], out_dir: str | Path = "reports") -> Path:
    out_path = Path(out_dir) / "storage_audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Storage Audit",
        "",
        f"- Persist requested: {storage_summary.get('persist_requested', False)}",
        f"- Persist attempted: {storage_summary.get('persist_attempted', False)}",
        f"- Persisted: {storage_summary.get('persisted', False)}",
        f"- DSN configured: {storage_summary.get('dsn_configured', False)}",
        f"- DSN masked: `{storage_summary.get('dsn_masked') or '<not configured>'}`",
        f"- Storage backend: {storage_summary.get('storage_backend', 'postgres')}",
        f"- Scan id: `{storage_summary.get('scan_id') or '<not persisted>'}`",
        "",
        "## Records",
        "",
    ]
    records = storage_summary.get("records", {})
    if records:
        for name, count in records.items():
            lines.append(f"- {name}: {count}")
    else:
        lines.append("- None.")
    lines.extend(
        [
            "",
            "## Status",
            "",
            f"- Warning: {storage_summary.get('warning') or 'None.'}",
            f"- Error: {storage_summary.get('error') or 'None.'}",
        ]
    )
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def write_pgvector_audit(storage_summary: dict[str, Any], out_dir: str | Path = "reports") -> Path:
    out_path = Path(out_dir) / "pgvector_audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# pgvector Audit",
        "",
        f"- pgvector requested: {storage_summary.get('pgvector_requested', False)}",
        f"- DSN configured: {storage_summary.get('dsn_configured', False)}",
        f"- Extension available: {storage_summary.get('pgvector_extension_available', 'unknown')}",
        f"- Embeddings table ready: {storage_summary.get('pgvector_embeddings_table_ready', False)}",
        "",
        "## Warnings",
        "",
    ]
    warnings = storage_summary.get("pgvector_warnings", [])
    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("- None.")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def _base_schema_sql() -> str:
    text = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    return text.split(PGVECTOR_START, 1)[0].strip()


def _pgvector_schema_sql() -> str:
    text = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    if PGVECTOR_START not in text or PGVECTOR_END not in text:
        return ""
    section = text.split(PGVECTOR_START, 1)[1].split(PGVECTOR_END, 1)[0]
    return section.strip()


def _insert_scan(cursor, scan_id: str, scan_result: ScanResult, payload: dict[str, Any], Json) -> None:
    cursor.execute(
        """
        INSERT INTO migrationlens_meta.scans (
            id, generated_at, code_path, files_scanned, findings_count,
            readiness_score, readiness_status, schema_summary, schema_impact_summary,
            validation_summary, security_summary, storage_summary
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            scan_id,
            scan_result.generated_at,
            scan_result.code_path,
            scan_result.files_scanned,
            len(scan_result.findings),
            scan_result.readiness.score if scan_result.readiness else None,
            scan_result.readiness.status if scan_result.readiness else None,
            Json(payload.get("schema_summary", {})),
            Json(payload.get("schema_impact_summary", {})),
            Json(payload.get("validation_summary", {})),
            Json(payload.get("security_summary", {})),
            Json(payload.get("storage_summary", {})),
        ),
    )


def _insert_files_and_functions(cursor, scan_id: str, scan_result: ScanResult, Json) -> tuple[dict[str, int], dict[tuple[str, str], int]]:
    file_ids: dict[str, int] = {}
    function_ids: dict[tuple[str, str], int] = {}
    file_paths = sorted({touchpoint.file_path for touchpoint in scan_result.touchpoints} | {finding.file_path for finding in scan_result.findings})
    for file_path in file_paths:
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.files (scan_id, file_path, metadata)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (scan_id, file_path, Json({})),
        )
        file_ids[file_path] = cursor.fetchone()[0]
    function_names = set()
    for touchpoint in scan_result.touchpoints:
        function_names.add((touchpoint.file_path, touchpoint.function_name or "<module>"))
    for finding in scan_result.findings:
        function_names.add((finding.file_path, finding.function_name or "<module>"))
    for file_path, function_name in sorted(function_names):
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.functions (scan_id, file_id, function_name, metadata)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (scan_id, file_ids[file_path], function_name, Json({})),
        )
        function_ids[(file_path, function_name)] = cursor.fetchone()[0]
    return file_ids, function_ids


def _insert_touchpoints(cursor, scan_id: str, scan_result: ScanResult, file_ids: dict[str, int], function_ids: dict[tuple[str, str], int], Json) -> None:
    for touchpoint in scan_result.touchpoints:
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.touchpoints (
                scan_id, file_id, function_id, line_number, touchpoint_type,
                source_text, context, confidence, metadata
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                scan_id,
                file_ids[touchpoint.file_path],
                function_ids[(touchpoint.file_path, touchpoint.function_name or "<module>")],
                touchpoint.line_number,
                touchpoint.touchpoint_type,
                touchpoint.source_text,
                touchpoint.context,
                touchpoint.confidence,
                Json(touchpoint.metadata),
            ),
        )


def _insert_schema_objects(cursor, scan_id: str, scan_result: ScanResult, Json) -> None:
    seen = set()
    for table in scan_result.schema_summary.get("top_touched_tables", []):
        name = table.get("name")
        if name:
            seen.add(("table", name, None, {}))
    for entry in scan_result.schema_impact_summary.get("top_touched_tables", []):
        name = entry.get("name")
        if name:
            seen.add(("table", name, None, {"count": entry.get("count", 0)}))
    for entry in scan_result.schema_impact_summary.get("top_touched_columns", []):
        name = entry.get("name")
        if name:
            parent = name.split(".", 1)[0] if "." in name else None
            seen.add(("column", name, parent, {"count": entry.get("count", 0)}))
    for entry in scan_result.schema_impact_summary.get("touched_routines", []):
        name = entry.get("name")
        if name:
            seen.add(("routine", name, None, {"count": entry.get("count", 0)}))
    for object_type, object_name, parent_name, metadata in sorted(seen):
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.schema_objects (scan_id, object_type, object_name, parent_name, metadata)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            """,
            (scan_id, object_type, object_name, parent_name, Json(metadata)),
        )


def _upsert_rules(cursor, scan_result: ScanResult, Json) -> None:
    seen: dict[str, Any] = {}
    for finding in scan_result.findings:
        seen.setdefault(
            finding.rule_id,
            {
                "category": finding.category,
                "severity": finding.severity,
                "risk_level": finding.risk_level,
            },
        )
    for rule_id, rule in seen.items():
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.rules (rule_id, category, severity, risk_level, metadata)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (rule_id) DO UPDATE
            SET category = EXCLUDED.category,
                severity = EXCLUDED.severity,
                risk_level = EXCLUDED.risk_level,
                metadata = EXCLUDED.metadata
            """,
            (rule_id, rule["category"], rule["severity"], rule["risk_level"], Json({})),
        )


def _insert_findings(cursor, scan_id: str, scan_result: ScanResult, file_ids: dict[str, int], function_ids: dict[tuple[str, str], int], Json) -> dict[tuple[str, str, int, str], int]:
    finding_ids: dict[tuple[str, str, int, str], int] = {}
    for finding in scan_result.findings:
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.findings (
                scan_id, rule_id, file_id, function_id, line_number, category, severity, risk_level,
                risk_score, confidence, pattern_text, message, explanation, suggested_fix,
                validation_status, schema_mapping_confidence, touched_tables, touched_columns,
                touched_routines, metadata
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                scan_id,
                finding.rule_id,
                file_ids[finding.file_path],
                function_ids[(finding.file_path, finding.function_name or "<module>")],
                finding.line_number,
                finding.category,
                finding.severity,
                finding.risk_level,
                finding.risk_score,
                finding.confidence,
                finding.pattern_text,
                finding.message,
                finding.explanation,
                finding.suggested_fix,
                finding.validation_status,
                finding.schema_mapping_confidence,
                Json(finding.touched_tables),
                Json(finding.touched_columns),
                Json(finding.touched_routines),
                Json(finding.metadata),
            ),
        )
        finding_ids[_finding_key(finding)] = cursor.fetchone()[0]
    return finding_ids


def _insert_fix_suggestions(cursor, scan_result: ScanResult, finding_ids: dict[tuple[str, str, int, str], int]) -> None:
    for finding in scan_result.findings:
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.fix_suggestions (
                finding_id, rule_id, original_text, suggested_fix, explanation, confidence
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                finding_ids[_finding_key(finding)],
                finding.rule_id,
                finding.pattern_text,
                finding.suggested_fix,
                finding.explanation,
                finding.confidence,
            ),
        )


def _insert_fix_validations(cursor, scan_result: ScanResult, finding_ids: dict[tuple[str, str, int, str], int], Json) -> None:
    for finding in scan_result.findings:
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.fix_validations (
                finding_id, validation_status, validation_mode, validation_message, metadata
            ) VALUES (%s, %s, %s, %s, %s)
            """,
            (
                finding_ids[_finding_key(finding)],
                finding.validation_status,
                finding.metadata.get("validation_mode"),
                finding.metadata.get("validation_message", ""),
                Json(
                    {
                        "touched_tables": finding.touched_tables,
                        "touched_columns": finding.touched_columns,
                        "touched_routines": finding.touched_routines,
                    }
                ),
            ),
        )


def _insert_blast_radius_edges(cursor, scan_id: str, scan_result: ScanResult) -> None:
    for edge in scan_result.graph_edges:
        cursor.execute(
            """
            INSERT INTO migrationlens_meta.blast_radius_edges (scan_id, source_node, target_node, relationship)
            VALUES (%s, %s, %s, %s)
            """,
            (scan_id, edge.source, edge.target, edge.relationship),
        )


def _finding_key(finding) -> tuple[str, str, int, str]:
    return (finding.rule_id, finding.file_path, finding.line_number, finding.pattern_text)


def _schema_object_count(scan_result: ScanResult) -> int:
    return (
        len(scan_result.schema_impact_summary.get("top_touched_tables", []))
        + len(scan_result.schema_impact_summary.get("top_touched_columns", []))
        + len(scan_result.schema_impact_summary.get("touched_routines", []))
    )


def _clean_error(error: object) -> str:
    text = str(error).replace("\n", " ")
    return " ".join(text.split())[:300]
