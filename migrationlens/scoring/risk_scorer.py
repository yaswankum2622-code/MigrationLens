from __future__ import annotations

import re

from migrationlens.models import Finding


def clamp_score(score: float) -> int:
    return int(max(0, min(100, round(score))))


def risk_band(score: int) -> str:
    if score <= 30:
        return "low"
    if score <= 50:
        return "medium"
    if score <= 65:
        return "high"
    return "critical"


KNOWN_DYNAMIC_RISK = re.compile(
    r"JSON_EXTRACT|JSON_CONTAINS|JSON_UNQUOTE|GROUP_CONCAT|IFNULL|FIND_IN_SET|DATE_FORMAT|SQL_CALC_FOUND_ROWS|`[^`]+`|LIMIT\s+\d+\s*,\s*\d+|\bCALL\b|'0000-00-00'",
    re.IGNORECASE,
)


class RiskScorer:
    def score(self, finding: Finding) -> Finding:
        score = finding.risk_score * max(0.4, finding.confidence)
        normalized_path = finding.file_path.replace("\\", "/").lower()
        if any(part in normalized_path for part in ("routes/", "api/", "services/")):
            score += 6
        if any(part in normalized_path for part in ("tests/", "scripts/")):
            score -= 10
        finding.risk_score = clamp_score(score)
        band = risk_band(finding.risk_score)
        finding.metadata["risk_band"] = band
        finding.severity = self._final_severity(finding, band)
        return finding

    def score_many(self, findings: list[Finding]) -> list[Finding]:
        return [self.score(finding) for finding in findings]

    def _final_severity(self, finding: Finding, band: str) -> str:
        original = finding.severity.lower()
        if finding.rule_id == "DYNAMIC_SQL_001":
            return "high" if KNOWN_DYNAMIC_RISK.search(finding.pattern_text) else "medium"
        if finding.rule_id == "MYSQL_PROC_001":
            return "high"
        if finding.rule_id == "MYSQL_PROC_002":
            return "high"
        if original == "critical" and band in {"low", "medium"}:
            return "high"
        return band
