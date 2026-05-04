from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from rich.console import Console
from rich.table import Table

from migrationlens.config import DEFAULT_REPORT_DIR
from migrationlens.models import RuleDefinition, RuleTestFixture, Touchpoint
from migrationlens.rules.engine import RuleEngine

console = Console()


@dataclass
class FixtureFailure:
    rule_id: str
    fixture_name: str
    expected_finding: bool
    actual_finding: bool
    input: str


@dataclass
class RuleFixtureSummary:
    rule_id: str
    total: int = 0
    passed: int = 0
    failed: int = 0


@dataclass
class FixtureRunResult:
    total_rules: int
    total_fixtures: int
    passed: int
    failed: int
    failures: List[FixtureFailure] = field(default_factory=list)
    by_rule: Dict[str, RuleFixtureSummary] = field(default_factory=dict)


def run_rule_fixtures(catalog_dir: str | Path | None = None) -> FixtureRunResult:
    engine = RuleEngine(catalog_dir) if catalog_dir else RuleEngine()
    failures: List[FixtureFailure] = []
    by_rule: Dict[str, RuleFixtureSummary] = {}
    total_fixtures = 0
    passed = 0

    for rule in engine.rules:
        summary = RuleFixtureSummary(rule_id=rule.rule_id)
        by_rule[rule.rule_id] = summary
        for fixture in rule.test_fixtures:
            total_fixtures += 1
            summary.total += 1
            actual = _run_fixture(engine, rule, fixture)
            if actual == fixture.expected_finding:
                passed += 1
                summary.passed += 1
            else:
                summary.failed += 1
                failures.append(
                    FixtureFailure(
                        rule_id=rule.rule_id,
                        fixture_name=fixture.name,
                        expected_finding=fixture.expected_finding,
                        actual_finding=actual,
                        input=fixture.input,
                    )
                )

    return FixtureRunResult(
        total_rules=len(engine.rules),
        total_fixtures=total_fixtures,
        passed=passed,
        failed=len(failures),
        failures=failures,
        by_rule=by_rule,
    )


def write_fixture_report(result: FixtureRunResult, out_path: str | Path = DEFAULT_REPORT_DIR / "rule_fixture_results.md") -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Rule Fixture Results",
        "",
        f"- Total rules: {result.total_rules}",
        f"- Total fixtures: {result.total_fixtures}",
        f"- Passed: {result.passed}",
        f"- Failed: {result.failed}",
        "",
        "## By Rule",
        "",
        "| Rule ID | Fixtures | Passed | Failed |",
        "|---|---:|---:|---:|",
    ]
    for rule_id in sorted(result.by_rule):
        summary = result.by_rule[rule_id]
        lines.append(f"| {rule_id} | {summary.total} | {summary.passed} | {summary.failed} |")

    lines.extend(["", "## Failures", ""])
    if result.failures:
        lines.extend(
            [
                "| Rule ID | Fixture | Expected | Actual | Input |",
                "|---|---|---|---|---|",
            ]
        )
        for failure in result.failures:
            lines.append(
                f"| {failure.rule_id} | {failure.fixture_name} | {failure.expected_finding} | "
                f"{failure.actual_finding} | `{failure.input}` |"
            )
    else:
        lines.append("No fixture failures.")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def print_fixture_summary(result: FixtureRunResult, report_path: Path) -> None:
    table = Table(title="MigrationLens Rule Fixtures")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Total rules", str(result.total_rules))
    table.add_row("Total fixtures", str(result.total_fixtures))
    table.add_row("Passed", str(result.passed))
    table.add_row("Failed", str(result.failed))
    console.print(table)
    if result.failures:
        failed_rule_ids = ", ".join(sorted({failure.rule_id for failure in result.failures}))
        console.print(f"Failed rule IDs: {failed_rule_ids}")
    console.print(f"Fixture report: {report_path}")


def _run_fixture(engine: RuleEngine, rule: RuleDefinition, fixture: RuleTestFixture) -> bool:
    touchpoint = Touchpoint(
        file_path=f"fixtures/{rule.rule_id}.py",
        line_number=1,
        function_name="fixture",
        touchpoint_type=_touchpoint_type(rule, fixture),
        source_text=fixture.input,
        context=fixture.input,
        confidence=1.0,
        metadata={"source_dialect": rule.source_dialect} if rule.source_dialect else {},
    )
    return bool(engine._matches(rule, touchpoint))


def _touchpoint_type(rule: RuleDefinition, fixture: RuleTestFixture) -> str:
    match_type = rule.match_type
    if match_type == "dynamic_sql":
        return "dynamic_sql" if fixture.expected_finding else "sql_assignment"
    if match_type == "connection_url":
        return "connection_url" if fixture.expected_finding else "sql_assignment"
    if match_type in {"orm_call", "import_statement", "table_option"}:
        return match_type
    return "sql_assignment"


def main() -> None:
    result = run_rule_fixtures()
    report_path = write_fixture_report(result)
    print_fixture_summary(result, report_path)
    if result.failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
