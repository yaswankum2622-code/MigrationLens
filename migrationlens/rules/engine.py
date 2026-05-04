from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, List

import yaml

from migrationlens.config import RULE_CATALOG_DIR
from migrationlens.models import Finding, RuleDefinition, Touchpoint


class RuleEngine:
    def __init__(self, catalog_dir: str | Path = RULE_CATALOG_DIR) -> None:
        self.catalog_dir = Path(catalog_dir)
        self.rules = self.load_rules()

    def load_rules(self) -> List[RuleDefinition]:
        if not self.catalog_dir.exists():
            raise FileNotFoundError(f"Rule catalog directory does not exist: {self.catalog_dir}")

        rules: List[RuleDefinition] = []
        for path in sorted(self.catalog_dir.glob("*.yml")) + sorted(self.catalog_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            if isinstance(data, list):
                rules.extend(RuleDefinition(**item) for item in data)
            else:
                rules.append(RuleDefinition(**data))
        if not rules:
            raise ValueError(f"No YAML rules found in rule catalog: {self.catalog_dir}")
        return rules

    def match(self, touchpoints: Iterable[Touchpoint]) -> List[Finding]:
        findings: List[Finding] = []
        seen = set()
        for touchpoint in touchpoints:
            for rule in self.rules:
                if not self._matches(rule, touchpoint):
                    continue
                key = (rule.rule_id, touchpoint.file_path, touchpoint.line_number, touchpoint.source_text)
                if key in seen:
                    continue
                seen.add(key)
                confidence = round(min(1.0, rule.confidence * touchpoint.confidence), 2)
                findings.append(
                    Finding(
                        rule_id=rule.rule_id,
                        file_path=touchpoint.file_path,
                        line_number=touchpoint.line_number,
                        function_name=touchpoint.function_name,
                        category=rule.category,
                        severity=rule.severity,
                        risk_level=rule.risk_level,
                        risk_score=rule.base_score,
                        confidence=confidence,
                        pattern_text=self._display_text(rule, touchpoint),
                        message=f"{rule.name}: {rule.category}",
                        explanation=rule.explanation,
                        suggested_fix=rule.postgres_fix,
                        touchpoint_type=touchpoint.touchpoint_type,
                        metadata={
                            "match_type": rule.match_type,
                            "references": rule.references,
                            "detected_tables": touchpoint.metadata.get("detected_tables", []),
                            "detected_functions": touchpoint.metadata.get("detected_functions", []),
                            "source_dialect": touchpoint.metadata.get("source_dialect", rule.source_dialect),
                        },
                    )
                )
        return findings

    def _matches(self, rule: RuleDefinition, touchpoint: Touchpoint) -> bool:
        text = touchpoint.source_text or ""
        pattern = rule.pattern
        match_type = rule.match_type
        touchpoint_dialect = str(touchpoint.metadata.get("source_dialect", "")).lower()
        if touchpoint_dialect in {"oracle", "mongodb"} and rule.rule_id.startswith("MYSQL_"):
            return False
        if touchpoint_dialect in {"java", "node", "csharp"} and rule.rule_id == "MYSQL_CASE_001":
            return False
        if rule.source_dialect:
            if touchpoint_dialect != rule.source_dialect.lower():
                return False

        if match_type == "contains":
            return pattern.lower() in text.lower()
        if match_type == "regex":
            return re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL) is not None
        if match_type == "orm_call":
            return touchpoint.touchpoint_type == "orm_call" and pattern.lower() in text.lower()
        if match_type == "import_statement":
            return touchpoint.touchpoint_type == "import_statement" and pattern.lower() in text.lower()
        if match_type == "connection_url":
            return touchpoint.touchpoint_type == "connection_url" or re.search(pattern, text, re.IGNORECASE)
        if match_type == "table_option":
            return touchpoint.touchpoint_type == "table_option" and pattern.lower() in text.lower()
        if match_type == "dynamic_sql":
            return touchpoint.touchpoint_type == "dynamic_sql"
        return False

    def _display_text(self, rule: RuleDefinition, touchpoint: Touchpoint) -> str:
        text = touchpoint.source_text.strip()
        if rule.rule_id == "MYSQL_CONN_001":
            return _mask_connection_url(text)
        return text


def _mask_connection_url(value: str) -> str:
    return re.sub(r"(mysql(?:\+pymysql)?://)([^:@/]+):([^@/]+)@", r"\1***:***@", value, flags=re.IGNORECASE)
