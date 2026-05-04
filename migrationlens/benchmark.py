from __future__ import annotations

import json
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import click
from rich.console import Console
from rich.table import Table

from migrationlens.cli import run_scan
from migrationlens.models import Finding, ScanResult

console = Console()


@dataclass
class BenchmarkResult:
    expected_count: int
    actual_count: int
    matched_expected: int
    missed_expected: List[Dict[str, Any]]
    unexpected_findings: List[Dict[str, Any]]
    recall_percentage: float
    false_positive_percentage: float
    passed: bool
    scan_result: ScanResult


def load_expected_findings(expected_path: str | Path) -> List[Dict[str, Any]]:
    path = Path(expected_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    findings = data.get("expected_findings")
    if not isinstance(findings, list) or not findings:
        raise ValueError(f"Expected benchmark file must contain a non-empty expected_findings list: {path}")
    return findings


def evaluate_benchmark(
    code_path: str | Path,
    expected_path: str | Path,
    out_path: str | Path,
    min_recall: float = 90.0,
    max_false_positive_percentage: float = 20.0,
) -> BenchmarkResult:
    expected = load_expected_findings(expected_path)
    out_path = Path(out_path)
    with tempfile.TemporaryDirectory(prefix="migrationlens_benchmark_") as scan_out_dir:
        scan_result = run_scan(code_path, scan_out_dir)
    result = compare_findings(scan_result, expected, min_recall, max_false_positive_percentage)
    write_benchmark_report(result, out_path)
    return result


def compare_findings(
    scan_result: ScanResult,
    expected: List[Dict[str, Any]],
    min_recall: float = 90.0,
    max_false_positive_percentage: float = 20.0,
) -> BenchmarkResult:
    actual = list(scan_result.findings)
    matched_actual_indexes: set[int] = set()
    missed: List[Dict[str, Any]] = []

    for expected_item in expected:
        match_index = _find_match(expected_item, actual, matched_actual_indexes)
        if match_index is None:
            missed.append(expected_item)
        else:
            matched_actual_indexes.add(match_index)

    unexpected = [
        _finding_summary(finding)
        for index, finding in enumerate(actual)
        if index not in matched_actual_indexes
    ]

    expected_count = len(expected)
    actual_count = len(actual)
    matched_expected = expected_count - len(missed)
    recall = round((matched_expected / expected_count) * 100, 1) if expected_count else 100.0
    false_positive = round((len(unexpected) / actual_count) * 100, 1) if actual_count else 0.0
    passed = recall >= min_recall and false_positive <= max_false_positive_percentage

    return BenchmarkResult(
        expected_count=expected_count,
        actual_count=actual_count,
        matched_expected=matched_expected,
        missed_expected=missed,
        unexpected_findings=unexpected,
        recall_percentage=recall,
        false_positive_percentage=false_positive,
        passed=passed,
        scan_result=scan_result,
    )


def write_benchmark_report(result: BenchmarkResult, out_path: str | Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# MigrationLens Benchmark",
        "",
        "## Summary",
        "",
        f"- Expected findings: {result.expected_count}",
        f"- Actual findings: {result.actual_count}",
        f"- Matched expected: {result.matched_expected}",
        f"- Missed expected: {len(result.missed_expected)}",
        f"- Unexpected findings: {len(result.unexpected_findings)}",
        f"- Recall: {result.recall_percentage}%",
        f"- Approximate false-positive percentage: {result.false_positive_percentage}%",
        f"- Result: {'PASS' if result.passed else 'FAIL'}",
        "",
        "## Missed Expected Findings",
        "",
    ]
    if result.missed_expected:
        lines.extend(_expected_table(result.missed_expected))
    else:
        lines.append("No missed expected findings.")

    lines.extend(["", "## Unexpected Findings", ""])
    if result.unexpected_findings:
        lines.extend(_actual_table(result.unexpected_findings))
    else:
        lines.append("No unexpected findings.")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def print_summary(result: BenchmarkResult) -> None:
    table = Table(title="MigrationLens Benchmark")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Expected findings", str(result.expected_count))
    table.add_row("Actual findings", str(result.actual_count))
    table.add_row("Matched expected", str(result.matched_expected))
    table.add_row("Missed expected", str(len(result.missed_expected)))
    table.add_row("Unexpected findings", str(len(result.unexpected_findings)))
    table.add_row("Recall", f"{result.recall_percentage}%")
    table.add_row("Approx false-positive", f"{result.false_positive_percentage}%")
    table.add_row("Result", "PASS" if result.passed else "FAIL")
    console.print(table)

    if not result.passed:
        if result.missed_expected:
            console.print("Missed expected findings:")
            for item in result.missed_expected:
                console.print(f"  - {_expected_label(item)}")
        if result.unexpected_findings:
            console.print("Unexpected findings:")
            for item in result.unexpected_findings:
                console.print(f"  - {_actual_label(item)}")


@click.command()
@click.option("--code-path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--expected", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--out", required=True, type=click.Path(path_type=Path))
def main(code_path: Path, expected: Path, out: Path) -> None:
    """Evaluate scanner output against demo-app benchmark ground truth."""
    try:
        result = evaluate_benchmark(code_path, expected, out)
    except (FileNotFoundError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
    print_summary(result)
    console.print(f"Benchmark report: {out}")
    if not result.passed:
        raise click.ClickException("Benchmark criteria failed.")


def _find_match(expected_item: Dict[str, Any], actual: List[Finding], used_indexes: set[int]) -> Optional[int]:
    for index, finding in enumerate(actual):
        if index in used_indexes:
            continue
        if _matches_expected(expected_item, finding):
            return index
    return None


def _matches_expected(expected_item: Dict[str, Any], finding: Finding) -> bool:
    file_path = _normalize(finding.file_path)
    pattern = _normalize(finding.pattern_text)
    return (
        expected_item["rule_id"] == finding.rule_id
        and _normalize(expected_item["file_contains"]) in file_path
        and _normalize(expected_item["pattern_contains"]) in pattern
        and expected_item["expected_severity"].lower() == finding.severity.lower()
        and expected_item["expected_risk_level"] == finding.risk_level
    )


def _normalize(value: str) -> str:
    normalized = str(value).replace("\\", "/").lower()
    return re.sub(r"\s+", " ", normalized).strip()


def _finding_summary(finding: Finding) -> Dict[str, Any]:
    return {
        "rule_id": finding.rule_id,
        "file_path": finding.file_path,
        "line_number": finding.line_number,
        "severity": finding.severity,
        "risk_level": finding.risk_level,
        "pattern_text": finding.pattern_text,
    }


def _expected_table(items: List[Dict[str, Any]]) -> List[str]:
    lines = [
        "| Rule | File Contains | Pattern Contains | Severity | Risk Level |",
        "|---|---|---|---|---|",
    ]
    for item in items:
        lines.append(
            f"| {item['rule_id']} | `{item['file_contains']}` | `{item['pattern_contains']}` | "
            f"{item['expected_severity']} | {item['expected_risk_level']} |"
        )
    return lines


def _actual_table(items: List[Dict[str, Any]]) -> List[str]:
    lines = [
        "| Rule | File | Line | Severity | Risk Level | Pattern |",
        "|---|---|---:|---|---|---|",
    ]
    for item in items:
        pattern = str(item["pattern_text"]).replace("\n", " ")[:100]
        lines.append(
            f"| {item['rule_id']} | `{item['file_path']}` | {item['line_number']} | "
            f"{item['severity']} | {item['risk_level']} | `{pattern}` |"
        )
    return lines


def _expected_label(item: Dict[str, Any]) -> str:
    return (
        f"{item['rule_id']} file_contains={item['file_contains']} "
        f"pattern_contains={item['pattern_contains']} severity={item['expected_severity']} "
        f"risk_level={item['expected_risk_level']}"
    )


def _actual_label(item: Dict[str, Any]) -> str:
    pattern = str(item["pattern_text"]).replace("\n", " ")[:100]
    return f"{item['rule_id']} {item['file_path']}:{item['line_number']} pattern={pattern}"


if __name__ == "__main__":
    main()
