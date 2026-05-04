import json
import os
from pathlib import Path

import pytest
from click.testing import CliRunner

from migrationlens.cli import cli, run_scan
from migrationlens.models import Finding
from migrationlens.schema.models import ColumnSchema
from migrationlens.validation.sql_validator import (
    _postgres_type,
    _postgres_probe,
    _prepare_statement,
    validate_fix,
    validate_findings_with_summary,
)


DEMO_PATH = "data/demo_sakila/app"
SCHEMA_PATH = "data/demo_sakila/schema/sakila-schema.sql"


def test_sqlglot_mode_keeps_default_scan_stable(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    result = run_scan(DEMO_PATH, tmp_path, schema_file=SCHEMA_PATH, validation_mode="sqlglot")
    assert len(result.findings) == 37
    assert result.readiness.score == 15.4
    assert result.validation_summary["validation_mode"] == "sqlglot"
    assert result.validation_summary["postgres_sandbox_used"] is False


def test_postgres_mode_with_missing_dsn_does_not_crash(monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    finding = _finding("MYSQL_JSON_001", "customer.profile ->> 'city'")
    result = validate_fix(finding, mode="postgres")
    assert result.status == "NEEDS_REVIEW"
    assert result.postgres_sandbox_used is False
    assert result.warnings


def test_auto_mode_falls_back_to_sqlglot(monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    finding = _finding("MYSQL_DATE_001", "NULL")
    findings, summary = validate_findings_with_summary([finding], mode="auto")
    assert findings[0].validation_status == "VALIDATED"
    assert summary["validation_mode"] == "sqlglot"
    assert summary["postgres_sandbox_used"] is False


def test_dynamic_sql_remains_needs_review_in_postgres_mode(monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    finding = _finding("DYNAMIC_SQL_001", "SELECT * FROM customer WHERE id = {customer_id}")
    assert validate_fix(finding, mode="postgres").status == "NEEDS_REVIEW"


def test_stored_procedure_remains_needs_review_in_postgres_mode(monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    finding = _finding("MYSQL_PROC_001", "CALL rewards.calculate_tier(%s)")
    assert validate_fix(finding, mode="postgres").status == "NEEDS_REVIEW"


def test_connection_url_remains_validated_in_postgres_mode(monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    finding = _finding("MYSQL_CONN_001", "postgresql+psycopg2://user:password@host:5432/database")
    assert validate_fix(finding, mode="postgres").status == "VALIDATED"


def test_invalid_sql_returns_failed_validation():
    finding = _finding("TEST_INVALID", "SELECT * FROM (")
    assert validate_fix(finding, mode="sqlglot").status == "FAILED_VALIDATION"


def test_prepare_statement_builder_uses_safe_select_candidate():
    assert _prepare_statement("SELECT 1") == "PREPARE migrationlens_validate_stmt AS SELECT 1"


def test_shadow_schema_type_mapping():
    assert _postgres_type(ColumnSchema(name="active", data_type="TINYINT(1)")) == "boolean"
    assert _postgres_type(ColumnSchema(name="profile", data_type="JSON")) == "jsonb"
    assert _postgres_type(ColumnSchema(name="created_at", data_type="DATETIME")) == "timestamp"
    assert _postgres_type(ColumnSchema(name="status", data_type="ENUM('new','paid')")) == "text"


def test_postgres_probe_falls_back_to_explain_after_prepare_error():
    class FakeCursor:
        def __init__(self):
            self.statements = []

        def execute(self, statement):
            self.statements.append(statement)
            if str(statement).startswith("PREPARE"):
                raise RuntimeError("prepare failed")

    cursor = FakeCursor()
    result = _postgres_probe(cursor, "SELECT 1")
    assert result == {"prepare": False, "explain": True}
    assert any(str(statement).startswith("EXPLAIN SELECT 1") for statement in cursor.statements)


def test_validation_summary_appears_in_json_report(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    result = run_scan(DEMO_PATH, tmp_path, schema_file=SCHEMA_PATH, validation_mode="sqlglot")
    payload = json.loads(Path(result.report_paths["json"]).read_text(encoding="utf-8"))
    assert payload["validation_summary"]["validation_mode"] == "sqlglot"
    assert "validated_count" in payload["validation_summary"]
    assert "postgres_sandbox_available" in payload["validation_summary"]


def test_cli_accepts_validation_mode(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "scan",
            "--code-path",
            DEMO_PATH,
            "--schema-file",
            SCHEMA_PATH,
            "--out-dir",
            str(tmp_path),
            "--validation-mode",
            "auto",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Validation mode" in result.output
    payload = json.loads((tmp_path / "migrationlens_findings.json").read_text(encoding="utf-8"))
    assert payload["validation_summary"]["requested_validation_mode"] == "auto"


@pytest.mark.skipif(
    not os.getenv("MIGRATIONLENS_POSTGRES_DSN"),
    reason="MIGRATIONLENS_POSTGRES_DSN is not configured",
)
def test_optional_postgres_validation_integration_if_configured():
    finding = _finding("MYSQL_DATE_001", "NULL")
    result = validate_fix(finding, mode="postgres")
    assert result.status in {"VALIDATED", "NEEDS_REVIEW"}


def _finding(rule_id: str, suggested_fix: str) -> Finding:
    return Finding(
        rule_id=rule_id,
        file_path="app.py",
        line_number=1,
        category="test",
        severity="medium",
        risk_level="REVIEW_REQUIRED",
        risk_score=50,
        confidence=1.0,
        pattern_text=suggested_fix,
        message="test",
        explanation="test",
        suggested_fix=suggested_fix,
    )
