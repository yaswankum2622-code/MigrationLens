from __future__ import annotations

from collections import Counter
from typing import Iterable

from migrationlens.models import Finding, ReadinessSummary


def compute_readiness_score(findings: Iterable[Finding]) -> ReadinessSummary:
    findings_list = list(findings)
    counts = Counter(f.severity.lower() for f in findings_list)
    dynamic_sql = sum(1 for f in findings_list if f.rule_id == "DYNAMIC_SQL_001")
    stored_proc = sum(1 for f in findings_list if f.rule_id == "MYSQL_PROC_001")
    validated = sum(1 for f in findings_list if f.validation_status == "VALIDATED")
    validated_ratio = validated / len(findings_list) if findings_list else 0.0

    score = (
        100
        - counts["critical"] * 4
        - counts["high"] * 2
        - counts["medium"] * 0.5
        - dynamic_sql * 1.5
        - stored_proc * 2
        + validated_ratio * 10
    )
    score = max(0.0, min(100.0, round(score, 1)))
    if score >= 85:
        status = "Ready with minor review"
    elif score >= 70:
        status = "Moderate migration risk"
    elif score >= 50:
        status = "High migration risk"
    else:
        status = "Not ready for cutover"

    return ReadinessSummary(
        score=score,
        status=status,
        total_findings=len(findings_list),
        severity_counts={
            "critical": counts["critical"],
            "high": counts["high"],
            "medium": counts["medium"],
            "low": counts["low"],
        },
        dynamic_sql_findings=dynamic_sql,
        stored_proc_findings=stored_proc,
        validated_fixes_ratio=round(validated_ratio, 2),
    )
