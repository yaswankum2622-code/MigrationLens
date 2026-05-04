from pathlib import Path

from migrationlens.rules.engine import RuleEngine
from migrationlens.rules.fixtures import run_rule_fixtures, write_fixture_report


def test_every_rule_has_positive_fixture():
    for rule in RuleEngine().rules:
        assert any(fixture.expected_finding for fixture in rule.test_fixtures), rule.rule_id


def test_every_rule_has_negative_fixture():
    for rule in RuleEngine().rules:
        assert any(not fixture.expected_finding for fixture in rule.test_fixtures), rule.rule_id


def test_fixture_runner_passes():
    result = run_rule_fixtures()
    assert result.total_rules >= 25
    assert result.total_fixtures >= result.total_rules * 2
    assert result.failed == 0
    assert result.passed == result.total_fixtures


def test_fixture_report_is_generated(tmp_path):
    result = run_rule_fixtures()
    report_path = write_fixture_report(result, tmp_path / "rule_fixture_results.md")
    assert report_path.exists()
    text = report_path.read_text(encoding="utf-8")
    assert "Total rules" in text
    assert "No fixture failures" in text


def test_total_rule_count_still_at_least_25():
    assert len(RuleEngine().rules) >= 25
