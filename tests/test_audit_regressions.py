import json
from pathlib import Path

from migrationlens.cli import run_scan
from migrationlens.parsing.code_parser import parse_python_file
from migrationlens.parsing.dynamic_sql_tracer import trace_dynamic_sql
from migrationlens.rules.engine import RuleEngine
from migrationlens.ui.dashboard import _plot_graph, build_findings_frame, summarize_security_audit


def test_rule_catalog_loads_required_rules():
    rule_ids = {rule.rule_id for rule in RuleEngine().rules}
    assert {
        "MYSQL_JSON_001",
        "MYSQL_LIMIT_001",
        "MYSQL_AGG_001",
        "MYSQL_CONN_001",
        "DYNAMIC_SQL_001",
        "MYSQL_DATE_001",
    }.issubset(rule_ids)


def test_parser_finds_json_extract():
    touchpoints = parse_python_file("data/demo_sakila/app/routes/customer.py")
    assert any("JSON_EXTRACT" in touchpoint.source_text for touchpoint in touchpoints)


def test_dynamic_sql_tracer_finds_runtime_sql():
    touchpoints = trace_dynamic_sql("data/demo_sakila/app/services/search.py")
    reasons = {touchpoint.metadata["dynamic_reason"] for touchpoint in touchpoints}
    assert "string concatenated SQL" in reasons
    assert ".format SQL" in reasons


def test_sarif_export_uses_version_210(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    sarif = json.loads(Path(result.report_paths["sarif"]).read_text(encoding="utf-8"))
    assert sarif["version"] == "2.1.0"


def test_readiness_score_bounds_from_scan(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    assert result.readiness is not None
    assert 0 <= result.readiness.score <= 100


def test_dashboard_empty_graph_returns_plotly_figure():
    figure = _plot_graph([], [])
    assert figure.to_dict()["data"] == []


def test_dashboard_findings_frame_includes_schema_columns(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path, schema_file="data/demo_sakila/schema/sakila-schema.sql")
    frame = build_findings_frame(result)
    assert "touched_tables" in frame.columns
    assert "touched_columns" in frame.columns
    assert len(frame) == len(result.findings)


def test_dashboard_security_summary_handles_missing_audit():
    summary = summarize_security_audit(None)
    assert summary["release_gate_passed"] is False
    assert summary["real_secret_count"] == 0
