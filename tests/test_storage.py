import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from migrationlens.cli import cli, run_scan
from migrationlens.storage.postgres_store import SCHEMA_SQL_PATH, serialize_scan_result


def test_storage_schema_sql_exists():
    assert SCHEMA_SQL_PATH.exists()
    text = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    assert "migrationlens_meta.scans" in text
    assert "migrationlens_meta.findings" in text
    assert "migrationlens_meta.embeddings" in text


def test_storage_module_imports():
    from migrationlens.storage import persist_scan_result, write_storage_audit

    assert callable(persist_scan_result)
    assert callable(write_storage_audit)


def test_serialize_scan_result_payload_is_valid(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    payload = serialize_scan_result(result)
    assert payload["code_path"] == "data\\demo_sakila\\app" or payload["code_path"] == "data/demo_sakila/app"
    assert len(payload["findings"]) == 37
    json.dumps(payload)


def test_persist_missing_dsn_does_not_crash(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        persist=True,
    )
    assert len(result.findings) == 37
    assert result.storage_summary["persist_requested"] is True
    assert result.storage_summary["persisted"] is False
    assert result.storage_summary["dsn_configured"] is False
    assert "skipped" in result.storage_summary["warning"].lower()
    assert (tmp_path / "storage_audit.md").exists()


def test_cli_accepts_persist_without_dsn(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "scan",
            "--code-path",
            "data/demo_sakila/app",
            "--schema-file",
            "data/demo_sakila/schema/sakila-schema.sql",
            "--out-dir",
            str(tmp_path),
            "--validation-mode",
            "sqlglot",
            "--persist",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Persistence warning" in result.output
    assert (tmp_path / "storage_audit.md").exists()


def test_pgvector_not_required_for_default_scan(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    assert len(result.findings) == 37


def test_enable_pgvector_without_persist_does_not_crash(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "scan",
            "--code-path",
            "data/demo_sakila/app",
            "--schema-file",
            "data/demo_sakila/schema/sakila-schema.sql",
            "--out-dir",
            str(tmp_path),
            "--validation-mode",
            "sqlglot",
            "--enable-pgvector",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "pgvector ignored" in result.output.lower()
    assert (tmp_path / "pgvector_audit.md").exists()


def test_missing_dsn_with_persist_pgvector_does_not_crash(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        persist=True,
        enable_pgvector=True,
    )
    assert len(result.findings) == 37
    assert result.storage_summary["pgvector_requested"] is True
    assert result.storage_summary["dsn_configured"] is False
    assert (tmp_path / "pgvector_audit.md").exists()


def test_pgvector_audit_report_generated(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_POSTGRES_DSN", raising=False)
    run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        persist=True,
        enable_pgvector=True,
    )
    text = (tmp_path / "pgvector_audit.md").read_text(encoding="utf-8")
    assert "pgvector requested" in text


@pytest.mark.skipif(
    not bool(__import__("os").getenv("MIGRATIONLENS_POSTGRES_DSN")),
    reason="MIGRATIONLENS_POSTGRES_DSN is not configured.",
)
def test_optional_storage_integration(tmp_path):
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        persist=True,
        enable_pgvector=True,
    )
    assert result.storage_summary["persist_requested"] is True
    assert result.storage_summary["persisted"] is True
