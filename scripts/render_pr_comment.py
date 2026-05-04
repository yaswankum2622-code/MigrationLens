from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from migrationlens.security.redactor import redact_text


COMMENT_MARKER = "<!-- migrationlens-pr-comment -->"


def render_pr_comment(scan_payload: dict[str, Any], benchmark_markdown: str = "") -> str:
    findings = scan_payload.get("findings", [])
    readiness = scan_payload.get("readiness") or {}
    validation = scan_payload.get("validation_summary") or {}
    severity_counts = Counter(str(finding.get("severity", "")).lower() for finding in findings)
    benchmark = parse_benchmark_markdown(benchmark_markdown)

    lines = [
        "## MigrationLens PR Summary",
        "",
        f"- Findings: {len(findings)}",
        f"- Readiness score: {readiness.get('score', 'n/a')}",
        f"- Readiness status: {readiness.get('status', 'n/a')}",
        f"- Severity counts: critical {severity_counts['critical']}, high {severity_counts['high']}, medium {severity_counts['medium']}, low {severity_counts['low']}",
        f"- Validation: validated {validation.get('validated_count', 0)}, needs review {validation.get('needs_review_count', 0)}, failed {validation.get('failed_count', 0)}",
    ]
    if benchmark:
        lines.extend(
            [
                f"- Benchmark result: {benchmark.get('Result', 'n/a')}",
                f"- Benchmark recall: {benchmark.get('Recall', 'n/a')}",
                f"- Benchmark false-positive rate: {benchmark.get('Approximate false-positive percentage', 'n/a')}",
            ]
        )
    lines.extend(
        [
            "",
            "### Reports",
            "",
            "- `reports/migrationlens_report.md`",
            "- `reports/migrationlens_findings.json`",
            "- `reports/migrationlens.sarif`",
        ]
    )
    return redact_text("\n".join(lines)).redacted_text


def parse_benchmark_markdown(markdown: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in markdown.splitlines():
        match = re.match(r"- ([^:]+):\s*(.+)$", line.strip())
        if match:
            result[match.group(1)] = match.group(2)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a concise MigrationLens PR comment.")
    parser.add_argument("--scan-json", required=True, type=Path)
    parser.add_argument("--benchmark-md", required=False, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    payload = json.loads(args.scan_json.read_text(encoding="utf-8"))
    benchmark_md = args.benchmark_md.read_text(encoding="utf-8") if args.benchmark_md and args.benchmark_md.exists() else ""
    comment = render_pr_comment(payload, benchmark_md)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(f"{COMMENT_MARKER}\n{comment}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
