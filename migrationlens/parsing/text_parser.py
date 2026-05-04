from __future__ import annotations

import re
from pathlib import Path

from migrationlens.models import Touchpoint


SUPPORTED_TEXT_SUFFIXES = {".java", ".js", ".ts", ".tsx", ".cs"}


DIALECT_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "oracle": [
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"\bROWNUM\b",
            r"\bCONNECT\s+BY\b|\bSTART\s+WITH\b",
            r"\bMERGE\s+INTO\b",
            r"\bNVL\s*\(",
            r"\bNVL2\s*\(",
            r"\bDECODE\s*\(",
            r"\bDUAL\b",
            r"\(\+\)",
            r"\bSYSDATE\b",
            r"\b(NEXTVAL|CURRVAL)\b",
            r"\bCREATE\s+(OR\s+REPLACE\s+)?(PROCEDURE|PACKAGE|FUNCTION)\b|\bPL/SQL\b",
        )
    ],
    "mongodb": [
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"\$lookup",
            r"\$elemMatch",
            r"\$regex",
            r"\.aggregate\s*\(|pipeline\s*=",
            r"\$unwind",
            r"\bObjectId\s*\(",
            r"\$text",
            r"\$in\b|\[[^\]]+]",
            r'"\w+"\s*:\s*\{',
        )
    ],
    "java": [
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"jdbc:mysql://",
            r"MySQL(?:5|8)?Dialect",
            r"createNativeQuery|@Query",
            r"\bCALL\b",
            r"JSON_EXTRACT|GROUP_CONCAT|LIMIT\s+\d+\s*,\s*\d+|`[^`]+`",
        )
    ],
    "node": [
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"\$queryRaw",
            r"sequelize\.query|Sequelize\.literal",
            r"dialect\s*:\s*['\"]mysql",
            r"mysql(?:\+pymysql)?://",
            r"\bCALL\b",
            r"JSON_EXTRACT|GROUP_CONCAT|LIMIT\s+\d+\s*,\s*\d+|`[^`]+`",
        )
    ],
    "csharp": [
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"FromSqlRaw|ExecuteSqlRaw",
            r"UseMySql|Pomelo",
            r"Server=.*Database=.*Uid=.*Pwd=",
            r"\bCALL\b",
            r"JSON_EXTRACT|GROUP_CONCAT|LIMIT\s+\d+\s*,\s*\d+|`[^`]+`",
        )
    ],
}


def parse_text_file(path: str | Path) -> list[Touchpoint]:
    source_path = Path(path)
    dialect = detect_text_dialect(source_path)
    if dialect is None:
        return []

    try:
        lines = source_path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return []

    touchpoints: list[Touchpoint] = []
    patterns = DIALECT_PATTERNS[dialect]
    for line_number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            continue
        if not any(pattern.search(stripped) for pattern in patterns):
            continue
        touchpoints.append(
            Touchpoint(
                file_path=str(source_path),
                line_number=line_number,
                function_name=None,
                touchpoint_type=f"{dialect}_text",
                source_text=stripped,
                context=stripped,
                confidence=0.88,
                metadata={
                    "source_dialect": dialect,
                    "parser_backend": "text",
                    "parser_fallback_used": False,
                    "node_type": "line",
                    "start_line": line_number,
                    "end_line": line_number,
                },
            )
        )
    return _dedupe_touchpoints(touchpoints)


def detect_text_dialect(path: Path) -> str | None:
    suffix = path.suffix.lower()
    normalized = path.as_posix().lower()
    if suffix == ".java":
        return "java"
    if suffix in {".js", ".ts", ".tsx"}:
        return "node"
    if suffix == ".cs":
        return "csharp"
    if "demo_oracle_preview" in normalized:
        return "oracle"
    if "demo_mflix_preview" in normalized:
        return "mongodb"
    return None


def _dedupe_touchpoints(touchpoints: list[Touchpoint]) -> list[Touchpoint]:
    seen = set()
    result = []
    for touchpoint in touchpoints:
        key = (touchpoint.file_path, touchpoint.line_number, touchpoint.source_text)
        if key in seen:
            continue
        seen.add(key)
        result.append(touchpoint)
    return result
