import json
from pathlib import Path

from click.testing import CliRunner

from migrationlens.cli import cli, run_scan
from migrationlens.schema.mysql_ddl_reader import parse_mysql_ddl, read_mysql_ddl


SCHEMA_PATH = "data/demo_sakila/schema/sakila-schema.sql"


def test_ddl_reader_parses_demo_schema():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    assert len(catalog.tables) == 10
    assert catalog.total_columns >= 30
    assert len(catalog.views) == 1
    assert len(catalog.routines) == 1


def test_ddl_reader_detects_customer_table():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    assert any(table.name == "customer" for table in catalog.tables)


def test_ddl_reader_detects_customer_profile_json_column():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    customer = next(table for table in catalog.tables if table.name == "customer")
    profile = next(column for column in customer.columns if column.name == "profile")
    assert profile.data_type == "JSON"
    assert "JSON" in catalog.risky_features


def test_ddl_reader_detects_auto_increment():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    customer = next(table for table in catalog.tables if table.name == "customer")
    customer_id = next(column for column in customer.columns if column.name == "customer_id")
    assert customer_id.auto_increment is True
    assert "AUTO_INCREMENT" in catalog.risky_features


def test_ddl_reader_detects_tinyint_one():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    customer = next(table for table in catalog.tables if table.name == "customer")
    active = next(column for column in customer.columns if column.name == "active")
    assert active.data_type == "TINYINT(1)"
    assert "TINYINT(1)" in catalog.risky_features


def test_ddl_reader_detects_enum():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    film = next(table for table in catalog.tables if table.name == "film")
    rating = next(column for column in film.columns if column.name == "rating")
    assert rating.data_type.startswith("ENUM(")
    assert "ENUM" in catalog.risky_features


def test_ddl_reader_detects_routine_and_view():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    assert catalog.routines[0].name == "calculate_tier"
    assert catalog.views[0].name == "customer_actor_rollup"


def test_unsupported_ddl_warns_without_crashing():
    catalog = parse_mysql_ddl("CREATE TABLE broken (id INT", source_path="<test>")
    assert catalog.tables == []
    assert catalog.warnings


def test_cli_scan_works_with_schema_file(tmp_path):
    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "scan",
            "--code-path",
            "data/demo_sakila/app",
            "--schema-file",
            SCHEMA_PATH,
            "--out-dir",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Schema tables" in result.output
    assert (tmp_path / "schema_reader_audit.md").exists()
    payload = json.loads((tmp_path / "migrationlens_findings.json").read_text(encoding="utf-8"))
    assert payload["schema_summary"]["tables"] == 10
    assert payload["schema_summary"]["routines"] == 1


def test_cli_scan_still_works_without_schema_file(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    assert len(result.findings) == 37
    assert result.schema_summary == {}
    assert Path(result.report_paths["json"]).exists()
