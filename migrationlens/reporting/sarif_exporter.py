from __future__ import annotations

import json
from pathlib import Path

from migrationlens.models import ScanResult


def write_sarif_report(scan_result: ScanResult, out_dir: str | Path) -> Path:
    out_path = Path(out_dir) / "migrationlens.sarif"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "MigrationLens",
                        "informationUri": "https://github.com/migrationlens/migrationlens",
                        "rules": _rules(scan_result),
                    }
                },
                "properties": {
                    "finding_count": len(scan_result.findings),
                    "readiness_score": scan_result.readiness.score if scan_result.readiness else None,
                    "readiness_status": scan_result.readiness.status if scan_result.readiness else None,
                    "validation_mode": scan_result.validation_summary.get("validation_mode"),
                    "validation_summary": scan_result.validation_summary,
                    "llm_summary": scan_result.llm_summary,
                    "security_summary": scan_result.security_summary,
                },
                "results": [_result(finding, scan_result) for finding in scan_result.findings],
            }
        ],
    }
    out_path.write_text(json.dumps(sarif, indent=2), encoding="utf-8")
    return out_path


def _rules(scan_result: ScanResult) -> list[dict]:
    seen = {}
    for finding in scan_result.findings:
        seen[finding.rule_id] = {
            "id": finding.rule_id,
            "name": finding.category,
            "shortDescription": {"text": finding.message},
            "fullDescription": {"text": finding.explanation},
            "properties": {"category": finding.category, "severity": finding.severity},
        }
    return list(seen.values())


def _result(finding, scan_result: ScanResult) -> dict:
    return {
        "ruleId": finding.rule_id,
        "level": _level(finding.severity),
        "message": {"text": finding.message},
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {"uri": finding.file_path.replace("\\", "/")},
                    "region": {"startLine": finding.line_number},
                }
            }
        ],
        "properties": {
            "risk_score": finding.risk_score,
            "category": finding.category,
            "validation_status": finding.validation_status,
            "suggested_fix": finding.suggested_fix,
            "touched_tables": finding.touched_tables,
            "touched_columns": finding.touched_columns,
            "touched_routines": finding.touched_routines,
            "schema_mapping_confidence": finding.schema_mapping_confidence,
            "validation_mode": scan_result.validation_summary.get("validation_mode"),
            "security_redaction_enabled": scan_result.security_summary.get("security_redaction_enabled", False),
        },
    }


def _level(severity: str) -> str:
    severity = severity.lower()
    if severity == "critical":
        return "error"
    if severity in {"high", "medium"}:
        return "warning"
    return "note"
