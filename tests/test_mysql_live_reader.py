import os
from pathlib import Path

import pytest
from click.testing import CliRunner

from migrationlens.cli import cli, run_scan
from migrationlens.schema.mysql_live_reader import (
    mask_mysql_dsn,
    read_mysql_live_schema,
    write_mysql_live_reader_audit,
)


class FakeResult:
    def __init__(self, rows=None, scalar_value=None):
        self.rows = rows or []
        self.scalar_value = scalar_value

    def scalar(self):
        return self.scalar_value

    def mappings(self):
        return self.rows


class FakeConnection:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, statement, params=None):
        sql = str(statement)
        if "SELECT DATABASE()" in sql:
            return FakeResult(scalar_value="sakila")
        if "information_schema.TABLES" in sql:
            return FakeResult(
                [
                    {
                        "TABLE_NAME": "customer",
                        "ENGINE": "InnoDB",
                        "TABLE_COLLATION": "utf8mb4_0900_ai_ci",
                    }
                ]
            )
        if "information_schema.COLUMNS" in sql:
            return FakeResult(
                [
                    {
                        "TABLE_NAME": "customer",
                        "COLUMN_NAME": "customer_id",
                        "COLUMN_TYPE": "int",
                        "IS_NULLABLE": "NO",
                        "COLUMN_DEFAULT": None,
                        "COLUMN_KEY": "PRI",
                        "EXTRA": "auto_increment",
                    },
                    {
                        "TABLE_NAME": "customer",
                        "COLUMN_NAME": "profile",
                        "COLUMN_TYPE": "json",
                        "IS_NULLABLE": "YES",
                        "COLUMN_DEFAULT": None,
                        "COLUMN_KEY": "",
                        "EXTRA": "",
                    },
                ]
            )
        if "information_schema.STATISTICS" in sql:
            return FakeResult(
                [
                    {
                        "TABLE_NAME": "customer",
                        "INDEX_NAME": "PRIMARY",
                        "COLUMN_NAME": "customer_id",
                        "NON_UNIQUE": 0,
                    }
                ]
            )
        if "information_schema.KEY_COLUMN_USAGE" in sql:
            return FakeResult([])
        if "information_schema.VIEWS" in sql:
            return FakeResult(
                [
                    {
                        "TABLE_NAME": "customer_view",
                        "VIEW_DEFINITION": "select customer_id from customer",
                    }
                ]
            )
        if "information_schema.ROUTINES" in sql:
            return FakeResult(
                [
                    {
                        "ROUTINE_NAME": "calculate_tier",
                        "ROUTINE_TYPE": "PROCEDURE",
                        "ROUTINE_DEFINITION": "begin select 1; end",
                    }
                ]
            )
        return FakeResult([])


class FakeEngine:
    def connect(self):
        return FakeConnection()


def test_live_reader_imports():
    assert callable(read_mysql_live_schema)


def test_mysql_dsn_masking():
    masked = mask_mysql_dsn("mysql+pymysql://user:secret@localhost:3306/sakila")
    assert masked == "mysql+pymysql://user:***@localhost:3306/sakila"
    assert "secret" not in masked


def test_missing_live_dsn_does_not_crash(monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_MYSQL_DSN", raising=False)
    catalog = read_mysql_live_schema()
    assert catalog.source_type == "live"
    assert catalog.dsn_configured is False
    assert catalog.connection_success is False
    assert catalog.warnings


def test_live_reader_returns_schema_catalog_from_mocked_rows(monkeypatch):
    import migrationlens.schema.mysql_live_reader as live_reader

    monkeypatch.setattr(live_reader, "create_engine", lambda *args, **kwargs: FakeEngine())
    catalog = read_mysql_live_schema("mysql+pymysql://user:secret@localhost/sakila")
    assert catalog.connection_success is True
    assert len(catalog.tables) == 1
    assert catalog.tables[0].name == "customer"
    assert catalog.tables[0].columns[1].name == "profile"
    assert catalog.views[0].name == "customer_view"
    assert catalog.routines[0].name == "calculate_tier"
    assert "JSON" in catalog.risky_features
    assert "secret" not in catalog.dsn_masked


def test_mysql_live_audit_report_generated(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_MYSQL_DSN", raising=False)
    catalog = read_mysql_live_schema()
    path = write_mysql_live_reader_audit(catalog, tmp_path)
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "DSN configured: False" in text


def test_cli_accepts_mysql_dsn_with_ddl_priority(tmp_path):
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "scan",
            "--code-path",
            "data/demo_sakila/app",
            "--schema-file",
            "data/demo_sakila/schema/sakila-schema.sql",
            "--mysql-dsn",
            "mysql+pymysql://user:secret@localhost/sakila",
            "--out-dir",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Schema source" in result.output
    assert "ddl" in result.output
    assert "secret" not in result.output


def test_schema_source_live_missing_dsn_cli_does_not_crash(tmp_path, monkeypatch):
    monkeypatch.delenv("MIGRATIONLENS_MYSQL_DSN", raising=False)
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "scan",
            "--code-path",
            "data/demo_sakila/app",
            "--out-dir",
            str(tmp_path),
            "--schema-source",
            "live",
        ],
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "mysql_live_reader_audit.md").exists()


def test_schema_source_priority_uses_ddl_in_auto(tmp_path):
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        mysql_dsn="mysql+pymysql://user:secret@localhost/sakila",
    )
    assert result.schema_summary["schema_source"] == "ddl"
    assert result.schema_summary["tables"] == 10


def test_ddl_reader_still_works_with_schema_source_ddl(tmp_path):
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        schema_source="ddl",
    )
    assert result.schema_summary["schema_source"] == "ddl"
    assert result.schema_summary["tables"] == 10


def test_normal_scan_without_schema_still_works(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    assert len(result.findings) == 37
    assert result.schema_summary == {}


@pytest.mark.skipif(
    not bool(os.getenv("MIGRATIONLENS_MYSQL_DSN")),
    reason="MIGRATIONLENS_MYSQL_DSN is not configured.",
)
def test_optional_mysql_live_reader_integration():
    catalog = read_mysql_live_schema()
    assert catalog.dsn_configured is True
    assert catalog.connection_success is True
