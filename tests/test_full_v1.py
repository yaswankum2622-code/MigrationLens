import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from migrationlens.benchmark import evaluate_benchmark, load_expected_findings
from migrationlens.cli import cli, run_scan
from migrationlens.models import Finding
from migrationlens.rules.engine import RuleEngine
from migrationlens.ui.dashboard import DEMOS, _plot_graph
from migrationlens.validation.sql_validator import validate_fix


DEMO_PATH = "data/demo_sakila/app"
EXPECTED_PATH = "data/benchmark/expected_findings.json"


@pytest.fixture(scope="module")
def demo_scan(tmp_path_factory):
    return run_scan(DEMO_PATH, tmp_path_factory.mktemp("reports"))


def test_rule_catalog_has_at_least_25_rules():
    assert len(RuleEngine().rules) >= 25


def test_every_rule_has_required_metadata():
    for rule in RuleEngine().rules:
        assert rule.rule_id
        assert rule.name
        assert rule.category
        assert rule.severity in {"low", "medium", "high", "critical"}
        assert rule.risk_level in {"WILL_BREAK", "MIGHT_BREAK", "REVIEW_REQUIRED"}
        assert rule.pattern
        assert rule.match_type
        assert rule.explanation
        assert rule.postgres_fix
        assert 0 <= rule.base_score <= 100
        assert 0 <= rule.confidence <= 1
        assert rule.references


def test_new_expected_rule_ids_exist():
    expected_rules = {item["rule_id"] for item in load_expected_findings(EXPECTED_PATH)}
    assert {
        "MYSQL_JSON_002",
        "MYSQL_JSON_003",
        "MYSQL_FUNC_001",
        "MYSQL_FUNC_002",
        "MYSQL_FUNC_003",
        "MYSQL_FUNC_004",
        "MYSQL_TYPE_001",
        "MYSQL_TYPE_002",
        "MYSQL_TYPE_003",
        "MYSQL_TIME_002",
        "MYSQL_CASE_001",
        "MYSQL_PAGINATION_002",
        "MYSQL_ORM_SQLA_003",
        "MYSQL_ORM_SQLA_004",
        "MYSQL_PROC_002",
    }.issubset(expected_rules)


def test_parser_and_rules_detect_new_sql_patterns(demo_scan):
    rule_ids = {finding.rule_id for finding in demo_scan.findings}
    assert "MYSQL_JSON_002" in rule_ids
    assert "MYSQL_JSON_003" in rule_ids
    assert "MYSQL_FUNC_003" in rule_ids
    assert "MYSQL_PAGINATION_002" in rule_ids
    assert "MYSQL_TYPE_001" in rule_ids


def test_benchmark_false_positive_percentage_is_at_most_15(tmp_path):
    result = evaluate_benchmark(DEMO_PATH, EXPECTED_PATH, tmp_path / "benchmark_latest.md")
    assert result.false_positive_percentage <= 15.0


def test_benchmark_recall_remains_at_least_90(tmp_path):
    result = evaluate_benchmark(DEMO_PATH, EXPECTED_PATH, tmp_path / "benchmark_latest.md")
    assert result.recall_percentage >= 90.0


def test_sarif_output_remains_valid(demo_scan):
    sarif_path = Path(demo_scan.report_paths["sarif"])
    payload = json.loads(sarif_path.read_text(encoding="utf-8"))
    assert payload["version"] == "2.1.0"
    assert len(payload["runs"][0]["results"]) == len(demo_scan.findings)


def test_markdown_report_contains_readiness_score(demo_scan):
    markdown = Path(demo_scan.report_paths["markdown"]).read_text(encoding="utf-8")
    assert f"- Readiness score: {demo_scan.readiness.score}" in markdown


def test_json_report_finding_count_matches_scan(demo_scan):
    payload = json.loads(Path(demo_scan.report_paths["json"]).read_text(encoding="utf-8"))
    assert len(payload["findings"]) == len(demo_scan.findings)


def test_json_report_readiness_matches_scan(demo_scan):
    payload = json.loads(Path(demo_scan.report_paths["json"]).read_text(encoding="utf-8"))
    assert payload["readiness"]["score"] == demo_scan.readiness.score


def test_cli_json_count_matches_terminal_output(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, ["scan", "--code-path", DEMO_PATH, "--out-dir", str(tmp_path)])
    assert result.exit_code == 0, result.output
    payload = json.loads((tmp_path / "migrationlens_findings.json").read_text(encoding="utf-8"))
    assert f"Findings found" in result.output
    assert str(len(payload["findings"])) in result.output


def test_streamlit_empty_graph_helper_does_not_crash():
    figure = _plot_graph([], [])
    assert figure.to_dict()["data"] == []


def test_streamlit_demo_selector_contains_deterministic_demo_labels():
    assert "MySQL / Sakila Python demo" in DEMOS
    assert "MongoDB deterministic demo" in DEMOS
    assert "Oracle deterministic demo" in DEMOS
    assert "Java JDBC / Hibernate demo" in DEMOS
    assert "Node / TypeScript demo" in DEMOS
    assert "C# / EF Core demo" in DEMOS
    assert DEMOS["MySQL / Sakila Python demo"]["preview"] is False
    assert DEMOS["MongoDB deterministic demo"]["preview"] is True
    assert DEMOS["Oracle deterministic demo"]["preview"] is True


def test_preview_demo_files_exist():
    assert Path("data/demo_mflix_preview/app.py").exists()
    assert Path("data/demo_oracle_preview/hr_service.py").exists()


def test_stored_procedure_validation_is_needs_review():
    finding = _finding("MYSQL_PROC_002", "app.py", 1, "CREATE PROCEDURE rewards.recalculate()")
    assert validate_fix(finding).status == "NEEDS_REVIEW"


def test_connection_url_output_is_masked(demo_scan):
    conn_findings = [finding for finding in demo_scan.findings if finding.rule_id == "MYSQL_CONN_001"]
    assert conn_findings
    assert "***:***" in conn_findings[0].pattern_text
    assert "sakila:sakila" not in conn_findings[0].pattern_text


def _finding(rule_id: str, file_path: str, line_number: int, pattern: str) -> Finding:
    return Finding(
        rule_id=rule_id,
        file_path=file_path,
        line_number=line_number,
        function_name=None,
        category="test",
        severity="medium",
        risk_level="REVIEW_REQUIRED",
        risk_score=50,
        confidence=0.9,
        pattern_text=pattern,
        message="test",
        explanation="test",
        suggested_fix="Rewrite and review in PostgreSQL.",
    )
