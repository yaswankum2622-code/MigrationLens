from __future__ import annotations

import hashlib
import re
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import sqlglot
from pydantic import BaseModel, Field
from sqlglot import exp

from migrationlens.models import Finding, ScanResult
from migrationlens.schema.models import SchemaCatalog, TableSchema


class SchemaMappingResult(BaseModel):
    finding_id: str
    file_path: str
    line_number: int
    rule_id: str
    touched_tables: List[str] = Field(default_factory=list)
    touched_columns: List[str] = Field(default_factory=list)
    touched_routines: List[str] = Field(default_factory=list)
    mapping_confidence: float = 0.0
    mapping_method: str = "none"
    warnings: List[str] = Field(default_factory=list)


def apply_schema_mapping(scan_result: ScanResult, catalog: Optional[SchemaCatalog]) -> List[SchemaMappingResult]:
    mappings = map_findings_to_schema(scan_result.findings, catalog)
    by_id = {mapping.finding_id: mapping for mapping in mappings}
    for finding in scan_result.findings:
        mapping = by_id.get(stable_finding_key(finding))
        if not mapping:
            continue
        finding.touched_tables = mapping.touched_tables
        finding.touched_columns = mapping.touched_columns
        finding.touched_routines = mapping.touched_routines
        finding.schema_mapping_confidence = mapping.mapping_confidence
        finding.metadata["schema_mapping_method"] = mapping.mapping_method
        if mapping.warnings:
            finding.metadata["schema_mapping_warnings"] = mapping.warnings
    scan_result.schema_impact_summary = build_schema_impact_summary(mappings)
    return mappings


def map_findings_to_schema(
    findings: Sequence[Finding],
    catalog: Optional[SchemaCatalog],
) -> List[SchemaMappingResult]:
    if catalog is None:
        return [
            SchemaMappingResult(
                finding_id=stable_finding_key(finding),
                file_path=finding.file_path,
                line_number=finding.line_number,
                rule_id=finding.rule_id,
            )
            for finding in findings
        ]
    return [map_finding_to_schema(finding, catalog) for finding in findings]


def map_finding_to_schema(finding: Finding, catalog: SchemaCatalog) -> SchemaMappingResult:
    text = finding.pattern_text or ""
    warnings: List[str] = []
    table_names = {table.name.lower(): table for table in catalog.tables}
    routine_names = {routine.name.lower(): routine.name for routine in catalog.routines}

    sqlglot_tables, sqlglot_warning = _extract_tables_sqlglot(text)
    if sqlglot_warning:
        warnings.append(_strip_ansi(sqlglot_warning))
    regex_tables = _extract_tables_regex(text)
    direct_tables = _extract_direct_table_mentions(text, table_names.keys())
    routine_calls = _extract_routine_calls(text, routine_names)

    touched_tables = _ordered_known_tables([*sqlglot_tables, *regex_tables, *direct_tables], table_names)
    touched_columns = _extract_columns(text, touched_tables, catalog)
    json_table, json_column = _extract_json_column(text, table_names)
    if json_table and json_table not in touched_tables:
        touched_tables.append(json_table)
    if json_column and json_column not in touched_columns:
        touched_columns.append(json_column)

    methods = []
    if sqlglot_tables:
        methods.append("sqlglot")
    if regex_tables:
        methods.append("regex")
    if direct_tables or touched_columns:
        methods.append("schema_name_match")
    if routine_calls:
        methods.append("routine_call")

    confidence = _confidence(
        used_sqlglot=bool(sqlglot_tables),
        touched_tables=touched_tables,
        touched_columns=touched_columns,
        touched_routines=routine_calls,
        warnings=warnings,
    )
    if not any([touched_tables, touched_columns, routine_calls]):
        methods = ["none"]
        warnings = []

    return SchemaMappingResult(
        finding_id=stable_finding_key(finding),
        file_path=finding.file_path,
        line_number=finding.line_number,
        rule_id=finding.rule_id,
        touched_tables=sorted(touched_tables),
        touched_columns=sorted(touched_columns),
        touched_routines=sorted(routine_calls),
        mapping_confidence=confidence,
        mapping_method="+".join(methods),
        warnings=warnings,
    )


def build_schema_impact_summary(mappings: Sequence[SchemaMappingResult]) -> Dict[str, object]:
    mapped = [mapping for mapping in mappings if _is_mapped(mapping)]
    table_counts = Counter(table for mapping in mappings for table in mapping.touched_tables)
    column_counts = Counter(column for mapping in mappings for column in mapping.touched_columns)
    routine_counts = Counter(routine for mapping in mappings for routine in mapping.touched_routines)
    confidence_values = [mapping.mapping_confidence for mapping in mapped]
    warnings = _dedupe(_strip_ansi(warning) for mapping in mappings for warning in mapping.warnings)
    return {
        "total_findings": len(mappings),
        "mapped_findings": len(mapped),
        "unmapped_findings": len(mappings) - len(mapped),
        "top_touched_tables": [
            {"name": name, "count": count} for name, count in table_counts.most_common(10)
        ],
        "top_touched_columns": [
            {"name": name, "count": count} for name, count in column_counts.most_common(10)
        ],
        "touched_routines": [
            {"name": name, "count": count} for name, count in routine_counts.most_common()
        ],
        "mapping_confidence": {
            "min": min(confidence_values) if confidence_values else 0.0,
            "max": max(confidence_values) if confidence_values else 0.0,
            "avg": round(sum(confidence_values) / len(confidence_values), 3) if confidence_values else 0.0,
        },
        "warnings": warnings,
    }


def write_schema_mapping_audit(
    mappings: Sequence[SchemaMappingResult],
    out_dir: str | Path = "reports",
) -> Path:
    out_path = Path(out_dir) / "schema_mapping_audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    summary = build_schema_impact_summary(mappings)
    lines = [
        "# Schema Mapping Audit",
        "",
        f"- Total findings: {summary['total_findings']}",
        f"- Mapped findings count: {summary['mapped_findings']}",
        f"- Unmapped findings count: {summary['unmapped_findings']}",
        "",
        "## Top Touched Tables",
        "",
    ]
    lines.extend(_count_lines(summary["top_touched_tables"]))
    lines.extend(["", "## Top Touched Columns", ""])
    lines.extend(_count_lines(summary["top_touched_columns"]))
    lines.extend(["", "## Routines Touched", ""])
    lines.extend(_count_lines(summary["touched_routines"]))
    lines.extend(
        [
            "",
            "## Mapping Confidence Summary",
            "",
            f"- Min: {summary['mapping_confidence']['min']}",
            f"- Max: {summary['mapping_confidence']['max']}",
            f"- Average: {summary['mapping_confidence']['avg']}",
            "",
            "## Warnings",
            "",
        ]
    )
    warnings = summary["warnings"]
    if warnings:
        for warning in warnings:
            lines.append(f"- {warning}")
    else:
        lines.append("- None.")

    lines.extend(["", "## Mapping Details", ""])
    lines.extend(
        [
            "| Rule | File | Line | Tables | Columns | Routines | Confidence | Method |",
            "|---|---|---:|---|---|---|---:|---|",
        ]
    )
    for mapping in mappings:
        lines.append(
            f"| {mapping.rule_id} | `{mapping.file_path}` | {mapping.line_number} | "
            f"{', '.join(mapping.touched_tables) or ''} | "
            f"{', '.join(mapping.touched_columns) or ''} | "
            f"{', '.join(mapping.touched_routines) or ''} | "
            f"{mapping.mapping_confidence} | {mapping.mapping_method} |"
        )
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def stable_finding_key(finding: Finding) -> str:
    raw = "|".join(
        [
            finding.rule_id,
            finding.file_path,
            str(finding.line_number),
            finding.pattern_text.strip(),
        ]
    )
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def _extract_tables_sqlglot(text: str) -> Tuple[List[str], Optional[str]]:
    if not _looks_like_sql(text):
        return [], None
    try:
        expressions = sqlglot.parse(text, read="mysql")
    except Exception as exc:  # noqa: BLE001 - mapping falls back to regex.
        return [], f"sqlglot table extraction failed: {exc}"
    tables = []
    for expression in expressions:
        for table in expression.find_all(exp.Table):
            if table.name:
                tables.append(table.name)
    return _dedupe(tables), None


def _extract_tables_regex(text: str) -> List[str]:
    patterns = [
        r"\bFROM\s+(`[^`]+`|[A-Za-z_][\w$\.]*)",
        r"\bJOIN\s+(`[^`]+`|[A-Za-z_][\w$\.]*)",
        r"\bUPDATE\s+(`[^`]+`|[A-Za-z_][\w$\.]*)",
        r"\bINSERT\s+INTO\s+(`[^`]+`|[A-Za-z_][\w$\.]*)",
        r"\bDELETE\s+FROM\s+(`[^`]+`|[A-Za-z_][\w$\.]*)",
    ]
    tables: List[str] = []
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            tables.append(_normalize_identifier(match.group(1)))
    return _dedupe(tables)


def _extract_direct_table_mentions(text: str, table_names: Iterable[str]) -> List[str]:
    mentions = []
    lowered = text.lower()
    for table in table_names:
        quoted = re.search(rf"`{re.escape(table)}`", lowered)
        qualified = re.search(
            rf"(?<![A-Za-z0-9_]){re.escape(table)}\s*\.\s*(?:c\s*\.)?[A-Za-z_]",
            lowered,
        )
        if quoted or qualified:
            mentions.append(table)
    return _dedupe(mentions)


def _extract_routine_calls(text: str, routine_names: Dict[str, str]) -> List[str]:
    matches = re.finditer(r"\bCALL\s+(`?[\w$]+`?\.)?(`?[\w$]+`?)\s*\(", text, re.IGNORECASE)
    routines = []
    for match in matches:
        schema_prefix = match.group(1) or ""
        routine_name = _normalize_identifier(match.group(2))
        known_name = routine_names.get(routine_name.lower())
        if not known_name:
            continue
        schema = _normalize_identifier(schema_prefix.rstrip(".")) if schema_prefix else ""
        routines.append(f"{schema}.{known_name}" if schema else known_name)
    return _dedupe(routines)


def _extract_columns(text: str, touched_tables: Sequence[str], catalog: SchemaCatalog) -> List[str]:
    table_lookup = {table.name.lower(): table for table in catalog.tables}
    columns = []
    for table_name in touched_tables:
        table = table_lookup.get(table_name.lower())
        if not table:
            continue
        columns.extend(_extract_columns_for_table(text, table))
    return _dedupe(columns)


def _extract_columns_for_table(text: str, table: TableSchema) -> List[str]:
    columns = []
    lowered = text.lower()
    aliases = _extract_aliases(text, table.name)
    table_tokens = {table.name.lower(), *aliases}
    for column in table.columns:
        column_name = column.name.lower()
        qualified = any(
            re.search(rf"(?<![A-Za-z0-9_])`?{re.escape(token)}`?\s*\.\s*`?{re.escape(column_name)}`?(?![A-Za-z0-9_])", lowered)
            for token in table_tokens
        )
        unqualified = re.search(rf"(?<![A-Za-z0-9_])`?{re.escape(column_name)}`?(?![A-Za-z0-9_])", lowered)
        orm_c_qualified = re.search(
            rf"(?<![A-Za-z0-9_]){re.escape(table.name.lower())}\s*\.\s*c\s*\.\s*{re.escape(column_name)}(?![A-Za-z0-9_])",
            lowered,
        )
        if qualified or orm_c_qualified or (unqualified and len(table_tokens) == 1):
            columns.append(f"{table.name}.{column.name}")
    return columns


def _extract_aliases(text: str, table_name: str) -> set[str]:
    aliases = set()
    pattern = rf"\b(?:FROM|JOIN|UPDATE|INTO)\s+`?{re.escape(table_name)}`?(?:\s+(?:AS\s+)?)?([A-Za-z_][\w$]*)?"
    for match in re.finditer(pattern, text, re.IGNORECASE):
        alias = match.group(1)
        if alias and alias.upper() not in {"WHERE", "JOIN", "ON", "GROUP", "ORDER", "LIMIT", "SET", "VALUES"}:
            aliases.add(alias.lower())
    return aliases


def _extract_json_column(text: str, table_names: Dict[str, TableSchema]) -> Tuple[Optional[str], Optional[str]]:
    match = re.search(r"\bJSON_EXTRACT\s*\(\s*`?([A-Za-z_][\w$]*)`?\s*\.\s*`?([A-Za-z_][\w$]*)`?", text, re.IGNORECASE)
    if not match:
        match = re.search(r"(?<![A-Za-z0-9_])`?([A-Za-z_][\w$]*)`?\s*\.\s*`?([A-Za-z_][\w$]*)`?", text)
    if not match:
        return None, None
    table_name = match.group(1).lower()
    column_name = match.group(2).lower()
    table = table_names.get(table_name)
    if not table:
        return None, None
    for column in table.columns:
        if column.name.lower() == column_name:
            return table.name, f"{table.name}.{column.name}"
    return table.name, None


def _ordered_known_tables(tables: Sequence[str], table_names: Dict[str, TableSchema]) -> List[str]:
    known = []
    for table in tables:
        normalized = _normalize_identifier(table).lower()
        if normalized in table_names:
            known.append(table_names[normalized].name)
    return _dedupe(known)


def _confidence(
    used_sqlglot: bool,
    touched_tables: Sequence[str],
    touched_columns: Sequence[str],
    touched_routines: Sequence[str],
    warnings: Sequence[str],
) -> float:
    if not any([touched_tables, touched_columns, touched_routines]):
        return 0.0
    score = 0.55
    if used_sqlglot:
        score += 0.2
    if touched_columns:
        score += 0.15
    if touched_routines:
        score += 0.15
    if warnings:
        score -= 0.1
    return round(max(0.1, min(score, 1.0)), 2)


def _is_mapped(mapping: SchemaMappingResult) -> bool:
    return bool(mapping.touched_tables or mapping.touched_columns or mapping.touched_routines)


def _looks_like_sql(text: str) -> bool:
    return bool(
        re.search(
            r"\b(SELECT|UPDATE|INSERT|DELETE|CALL|FROM|JOIN|WHERE|GROUP\s+BY|LIMIT)\b",
            text,
            re.IGNORECASE,
        )
    )


def _normalize_identifier(value: str) -> str:
    text = value.strip().strip("`\"[]")
    if "." in text:
        text = text.split(".")[-1]
    return text.strip("`\"[]")


def _dedupe(values: Iterable[str]) -> List[str]:
    seen = set()
    result = []
    for value in values:
        if not value:
            continue
        key = value.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(value)
    return result


def _count_lines(items: object) -> List[str]:
    if not items:
        return ["- None."]
    return [f"- `{item['name']}`: {item['count']}" for item in items]  # type: ignore[index]


def _strip_ansi(value: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", value)
