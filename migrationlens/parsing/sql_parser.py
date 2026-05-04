from __future__ import annotations

import logging
from typing import Any, Dict, List

import sqlglot
from sqlglot import exp

logging.getLogger("sqlglot").setLevel(logging.ERROR)


def parse_sql(sql: str, dialect: str = "mysql") -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "parse_success": False,
        "parse_error": None,
        "detected_functions": [],
        "detected_tables": [],
    }
    if not sql or not isinstance(sql, str):
        result["parse_error"] = "empty SQL"
        return result

    try:
        expressions = sqlglot.parse(sql, read=dialect)
    except Exception as exc:  # sqlglot raises several parser/tokenizer errors
        result["parse_error"] = str(exc)
        return result

    functions: List[str] = []
    tables: List[str] = []
    for expression in expressions:
        for node in expression.walk():
            if isinstance(node, exp.Anonymous):
                functions.append(str(node.name).upper())
            elif isinstance(node, exp.Func):
                key = getattr(node, "key", "") or node.__class__.__name__
                functions.append(str(key).upper())
            elif isinstance(node, exp.Table):
                tables.append(node.name)

    result["parse_success"] = True
    result["detected_functions"] = sorted(set(filter(None, functions)))
    result["detected_tables"] = sorted(set(filter(None, tables)))
    return result
