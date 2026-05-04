import json
from pathlib import Path

from click.testing import CliRunner

from migrationlens.cli import cli, run_scan
from migrationlens.mapping.schema_mapper import map_finding_to_schema
from migrationlens.models import Finding
from migrationlens.schema.mysql_ddl_reader import read_mysql_ddl


DEMO_PATH = "data/demo_sakila/app"
SCHEMA_PATH = "data/demo_sakila/schema/sakila-schema.sql"


def test_mapping_detects_customer_table_from_json_extract():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    mapping = map_finding_to_schema(
        _finding("MYSQL_JSON_001", "JSON_EXTRACT(customer.profile, '$.city')"),
        catalog,
    )
    assert "customer" in mapping.touched_tables


def test_mapping_detects_customer_profile_column():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    mapping = map_finding_to_schema(
        _finding("MYSQL_JSON_001", "SELECT JSON_EXTRACT(customer.profile, '$.city') FROM customer"),
        catalog,
    )
    assert "customer.profile" in mapping.touched_columns


def test_mapping_detects_orders_table_from_backtick_sql():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    mapping = map_finding_to_schema(_finding("MYSQL_IDENT_001", "SELECT * FROM `orders`"), catalog)
    assert mapping.touched_tables == ["orders"]


def test_mapping_detects_rewards_calculate_tier_routine():
    catalog = read_mysql_ddl(SCHEMA_PATH)
    mapping = map_finding_to_schema(
        _finding("MYSQL_PROC_001", "CALL rewards.calculate_tier(%s)"),
        catalog,
    )
    assert mapping.touched_routines == ["rewards.calculate_tier"]


def test_graph_includes_table_and_column_nodes_when_schema_exists(tmp_path):
    result = run_scan(DEMO_PATH, tmp_path, schema_file=SCHEMA_PATH)
    node_types = {node.type for node in result.graph_nodes}
    node_ids = {node.id for node in result.graph_nodes}
    assert "table" in node_types
    assert "column" in node_types
    assert "table:customer" in node_ids
    assert "column:customer.profile" in node_ids


def test_graph_still_works_without_schema(tmp_path):
    result = run_scan(DEMO_PATH, tmp_path)
    assert result.graph_nodes
    assert result.graph_edges
    assert result.schema_impact_summary == {}


def test_json_report_includes_touched_tables(tmp_path):
    result = run_scan(DEMO_PATH, tmp_path, schema_file=SCHEMA_PATH)
    payload = json.loads(Path(result.report_paths["json"]).read_text(encoding="utf-8"))
    assert "schema_impact_summary" in payload
    assert any("customer" in finding["touched_tables"] for finding in payload["findings"])


def test_sarif_includes_touched_tables_in_properties(tmp_path):
    result = run_scan(DEMO_PATH, tmp_path, schema_file=SCHEMA_PATH)
    sarif = json.loads(Path(result.report_paths["sarif"]).read_text(encoding="utf-8"))
    properties = sarif["runs"][0]["results"][0]["properties"]
    assert "touched_tables" in properties
    assert "schema_mapping_confidence" in properties


def test_cli_with_schema_file_preserves_finding_count(tmp_path):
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
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads((tmp_path / "migrationlens_findings.json").read_text(encoding="utf-8"))
    assert len(payload["findings"]) == 37
    assert payload["schema_impact_summary"]["mapped_findings"] > 0
    assert (tmp_path / "schema_mapping_audit.md").exists()


def test_cli_without_schema_file_still_works(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, ["scan", "--code-path", DEMO_PATH, "--out-dir", str(tmp_path)])
    assert result.exit_code == 0, result.output
    payload = json.loads((tmp_path / "migrationlens_findings.json").read_text(encoding="utf-8"))
    assert len(payload["findings"]) == 37
    assert payload["schema_impact_summary"] == {}


def _finding(rule_id: str, pattern: str) -> Finding:
    return Finding(
        rule_id=rule_id,
        file_path="app.py",
        line_number=1,
        category="test",
        severity="medium",
        risk_level="REVIEW_REQUIRED",
        risk_score=50,
        confidence=1.0,
        pattern_text=pattern,
        message="test",
        explanation="test",
        suggested_fix="test",
    )
