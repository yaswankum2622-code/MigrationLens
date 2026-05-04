import json
import re
from pathlib import Path

from click.testing import CliRunner

from migrationlens.benchmark import evaluate_benchmark, load_expected_findings, main as benchmark_main
from migrationlens.cli import cli, deduplicate_findings, run_scan
from migrationlens.models import Finding
from migrationlens.validation.sql_validator import validate_fix


EXPECTED_PATH = "data/benchmark/expected_findings.json"
DEMO_PATH = "data/demo_sakila/app"


def test_benchmark_evaluator_runs(tmp_path):
    runner = CliRunner()
    out_path = tmp_path / "benchmark_latest.md"
    result = runner.invoke(
        benchmark_main,
        ["--code-path", DEMO_PATH, "--expected", EXPECTED_PATH, "--out", str(out_path)],
    )
    assert result.exit_code == 0, result.output
    assert out_path.exists()
    assert "Recall" in result.output


def test_benchmark_recall_is_at_least_90(tmp_path):
    result = evaluate_benchmark(DEMO_PATH, EXPECTED_PATH, tmp_path / "benchmark_latest.md")
    assert result.recall_percentage >= 90.0
    assert result.false_positive_percentage <= 20.0


def test_required_expected_rules_are_found(tmp_path):
    required = {
        "MYSQL_JSON_001",
        "MYSQL_LIMIT_001",
        "MYSQL_AGG_001",
        "MYSQL_IDENT_001",
        "MYSQL_CONN_001",
        "MYSQL_ORM_SQLA_001",
        "MYSQL_ORM_SQLA_002",
        "MYSQL_TABLE_001",
        "MYSQL_TABLE_002",
        "MYSQL_PROC_001",
        "DYNAMIC_SQL_001",
        "MYSQL_DATE_001",
    }
    expected_rules = {item["rule_id"] for item in load_expected_findings(EXPECTED_PATH)}
    actual_rules = {finding.rule_id for finding in run_scan(DEMO_PATH, tmp_path).findings}
    assert required.issubset(expected_rules)
    assert required.issubset(actual_rules)


def test_duplicate_findings_are_removed_without_collapsing_distinct_findings():
    duplicate = _finding("MYSQL_JSON_001", "app.py", 7, "JSON_EXTRACT(profile, '$.city')")
    same = _finding("MYSQL_JSON_001", "app.py", 7, "JSON_EXTRACT(profile, '$.city')")
    distinct = _finding("MYSQL_JSON_001", "app.py", 8, "JSON_EXTRACT(profile, '$.city')")
    deduped = deduplicate_findings([duplicate, same, distinct])
    assert len(deduped) == 2
    assert {finding.line_number for finding in deduped} == {7, 8}


def test_dynamic_sql_validation_is_needs_review():
    finding = _finding("DYNAMIC_SQL_001", "app.py", 1, 'f"SELECT * FROM customer WHERE id = {id}"')
    assert validate_fix(finding).status == "NEEDS_REVIEW"


def test_connection_url_validation_is_validated():
    finding = _finding("MYSQL_CONN_001", "app.py", 1, "mysql+pymysql://user:pass@localhost/db")
    finding.suggested_fix = "postgresql+psycopg2://user:password@host:5432/database"
    assert validate_fix(finding).status == "VALIDATED"


def test_reports_and_cli_counts_match(tmp_path):
    runner = CliRunner()
    cli_result = runner.invoke(cli, ["scan", "--code-path", DEMO_PATH, "--out-dir", str(tmp_path)])
    assert cli_result.exit_code == 0, cli_result.output

    json_payload = json.loads((tmp_path / "migrationlens_findings.json").read_text(encoding="utf-8"))
    sarif_payload = json.loads((tmp_path / "migrationlens.sarif").read_text(encoding="utf-8"))
    markdown = (tmp_path / "migrationlens_report.md").read_text(encoding="utf-8")

    finding_count = len(json_payload["findings"])
    readiness_score = json_payload["readiness"]["score"]

    assert _extract_cli_metric(cli_result.output, "Findings found") == finding_count
    assert str(readiness_score) in cli_result.output
    assert f"- Findings found: {finding_count}" in markdown
    assert f"- Readiness score: {readiness_score}" in markdown
    assert len(sarif_payload["runs"][0]["results"]) == finding_count
    assert sarif_payload["runs"][0]["properties"]["finding_count"] == finding_count
    assert sarif_payload["runs"][0]["properties"]["readiness_score"] == readiness_score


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
        suggested_fix="postgresql+psycopg2://user:password@host:5432/database",
    )


def _extract_cli_metric(output: str, metric: str) -> int:
    pattern = rf"{re.escape(metric)}\s*[|│]\s*(\d+)\s*[|│]"
    match = re.search(pattern, output)
    assert match, output
    return int(match.group(1))
