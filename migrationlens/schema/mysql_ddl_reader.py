from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

import sqlglot

from migrationlens.schema.models import (
    ColumnSchema,
    ConstraintSchema,
    IndexSchema,
    RoutineSchema,
    SchemaCatalog,
    TableSchema,
    ViewSchema,
)


RISKY_FEATURES = {
    "AUTO_INCREMENT": re.compile(r"\bAUTO_INCREMENT\b", re.IGNORECASE),
    "TINYINT(1)": re.compile(r"\bTINYINT\s*\(\s*1\s*\)", re.IGNORECASE),
    "ENUM": re.compile(r"\bENUM\s*\(", re.IGNORECASE),
    "JSON": re.compile(r"\bJSON\b", re.IGNORECASE),
    "ENGINE=InnoDB": re.compile(r"\bENGINE\s*=\s*InnoDB\b", re.IGNORECASE),
    "DEFAULT CHARSET=utf8mb4": re.compile(r"\bDEFAULT\s+CHARSET\s*=\s*utf8mb4\b", re.IGNORECASE),
}


def read_mysql_ddl(path: str | Path) -> SchemaCatalog:
    ddl_path = Path(path)
    if not ddl_path.exists():
        raise FileNotFoundError(f"Schema file does not exist: {ddl_path}")
    return parse_mysql_ddl(ddl_path.read_text(encoding="utf-8"), source_path=str(ddl_path))


def parse_mysql_ddl(sql: str, source_path: Optional[str] = None) -> SchemaCatalog:
    catalog = SchemaCatalog(source_path=source_path, source_type="ddl")
    _try_sqlglot_parse(sql, catalog)

    table_blocks = _extract_create_table_blocks(sql, catalog)
    for table_name, body, options, raw in table_blocks:
        catalog.tables.append(_parse_table(table_name, body, options, raw, catalog))

    for view in _parse_views(sql):
        catalog.views.append(view)

    for routine in _parse_routines(sql):
        catalog.routines.append(routine)

    if re.search(r"\bCREATE\s+TABLE\b", sql, re.IGNORECASE) and not catalog.tables:
        catalog.warnings.append("Found CREATE TABLE text but could not parse any table definitions.")
    if not any([catalog.tables, catalog.views, catalog.routines]):
        catalog.warnings.append("No supported MySQL DDL objects were parsed.")

    _collect_global_risky_features(sql, catalog)
    return catalog


def write_schema_reader_audit(catalog: SchemaCatalog, out_dir: str | Path = "reports") -> Path:
    out_path = Path(out_dir) / "schema_reader_audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    risky_features = _flatten_risky_features(catalog.risky_features)

    lines = [
        "# Schema Reader Audit",
        "",
        f"- Schema file parsed: `{catalog.source_path or '<memory>'}`",
        f"- Table count: {len(catalog.tables)}",
        f"- Column count: {catalog.total_columns}",
        f"- Views count: {len(catalog.views)}",
        f"- Routines count: {len(catalog.routines)}",
        "",
        "## Risky MySQL Schema Features",
        "",
    ]
    if risky_features:
        for feature in risky_features:
            locations = ", ".join(catalog.risky_features.get(feature, []))
            lines.append(f"- {feature}: {locations}")
    else:
        lines.append("- None detected.")

    lines.extend(["", "## Parsed Tables", ""])
    if catalog.tables:
        lines.extend(["| Table | Columns | Engine | Charset |", "|---|---:|---|---|"])
        for table in catalog.tables:
            lines.append(
                f"| `{table.name}` | {len(table.columns)} | {table.engine or ''} | {table.charset or ''} |"
            )
    else:
        lines.append("- No tables parsed.")

    lines.extend(["", "## Warnings", ""])
    if catalog.warnings:
        for warning in catalog.warnings:
            lines.append(f"- {warning}")
    else:
        lines.append("- None.")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def _try_sqlglot_parse(sql: str, catalog: SchemaCatalog) -> None:
    statements = _strip_mysql_delimiters(_remove_routine_blocks(sql))
    for statement in _split_statements_for_sqlglot(statements):
        if not statement.strip():
            continue
        try:
            sqlglot.parse_one(statement, read="mysql")
        except Exception as exc:  # noqa: BLE001 - unsupported MySQL DDL should not stop scanning.
            keyword = statement.strip().split(None, 2)[:2]
            label = " ".join(keyword) if keyword else "statement"
            catalog.warnings.append(f"sqlglot could not parse {label}: {exc}")


def _strip_mysql_delimiters(sql: str) -> str:
    return re.sub(r"^\s*DELIMITER\s+\S+\s*$", "", sql, flags=re.IGNORECASE | re.MULTILINE)


def _remove_routine_blocks(sql: str) -> str:
    return re.sub(
        r"\bCREATE\s+(?:PROCEDURE|FUNCTION)\b.*?\bEND\s*//",
        "",
        sql,
        flags=re.IGNORECASE | re.DOTALL,
    )


def _split_statements_for_sqlglot(sql: str) -> Iterable[str]:
    for statement in sql.split(";"):
        text = statement.strip()
        if text and not text.upper().startswith(("CREATE PROCEDURE", "CREATE FUNCTION")):
            yield text + ";"


def _extract_create_table_blocks(sql: str, catalog: SchemaCatalog) -> List[Tuple[str, str, str, str]]:
    blocks: List[Tuple[str, str, str, str]] = []
    pattern = re.compile(r"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?", re.IGNORECASE)

    for match in pattern.finditer(sql):
        name_start = match.end()
        open_paren = sql.find("(", name_start)
        if open_paren == -1:
            catalog.warnings.append("CREATE TABLE statement missing opening parenthesis.")
            continue
        table_name = _normalize_identifier(sql[name_start:open_paren].strip())
        close_paren = _find_matching_paren(sql, open_paren)
        if close_paren == -1:
            catalog.warnings.append(f"CREATE TABLE {table_name or '<unknown>'} has unbalanced parentheses.")
            continue
        semicolon = sql.find(";", close_paren)
        if semicolon == -1:
            semicolon = len(sql)
            catalog.warnings.append(f"CREATE TABLE {table_name or '<unknown>'} is missing a semicolon.")
        body = sql[open_paren + 1 : close_paren]
        options = sql[close_paren + 1 : semicolon]
        raw = sql[match.start() : semicolon + 1]
        if table_name:
            blocks.append((table_name, body, options, raw))
        else:
            catalog.warnings.append("CREATE TABLE statement had an empty table name.")
    return blocks


def _parse_table(table_name: str, body: str, options: str, raw: str, catalog: SchemaCatalog) -> TableSchema:
    table = TableSchema(
        name=table_name,
        engine=_match_option(options, r"\bENGINE\s*=\s*([A-Za-z0-9_]+)"),
        charset=_match_option(options, r"\bDEFAULT\s+CHARSET\s*=\s*([A-Za-z0-9_]+)"),
        raw_options=options.strip(),
    )
    for feature, matcher in RISKY_FEATURES.items():
        if matcher.search(raw):
            _add_risky_feature(catalog, feature, table_name)

    for item in _split_sql_items(body):
        definition = item.strip()
        if not definition:
            continue
        upper = definition.upper()
        if upper.startswith("PRIMARY KEY"):
            columns = _extract_columns_from_parentheses(definition)
            table.indexes.append(
                IndexSchema(name="PRIMARY", columns=columns, primary=True, raw_definition=definition)
            )
            table.constraints.append(
                ConstraintSchema(
                    name="PRIMARY",
                    constraint_type="primary_key",
                    columns=columns,
                    raw_definition=definition,
                )
            )
            _mark_primary_columns(table, columns)
        elif re.match(r"^(UNIQUE\s+)?(?:KEY|INDEX)\b", definition, re.IGNORECASE):
            table.indexes.append(_parse_index(definition))
        elif re.match(r"^(CONSTRAINT\b|FOREIGN\s+KEY\b)", definition, re.IGNORECASE):
            table.constraints.append(_parse_constraint(definition))
        else:
            column = _parse_column(definition)
            if column:
                table.columns.append(column)
            else:
                catalog.warnings.append(f"Could not parse table item in {table_name}: {definition}")
    return table


def _parse_column(definition: str) -> Optional[ColumnSchema]:
    match = re.match(r"\s*(`[^`]+`|\"[^\"]+\"|\[[^\]]+\]|[A-Za-z_][\w$]*)\s+(.*)$", definition, re.DOTALL)
    if not match:
        return None
    name = _normalize_identifier(match.group(1))
    rest = match.group(2).strip()
    data_type = _extract_data_type(rest)
    default_match = re.search(r"\bDEFAULT\s+((?:'[^']*')|(?:\"[^\"]*\")|[^\s,]+)", rest, re.IGNORECASE)
    return ColumnSchema(
        name=name,
        data_type=data_type,
        nullable=not bool(re.search(r"\bNOT\s+NULL\b", rest, re.IGNORECASE)),
        default=default_match.group(1) if default_match else None,
        primary_key=bool(re.search(r"\bPRIMARY\s+KEY\b", rest, re.IGNORECASE)),
        auto_increment=bool(re.search(r"\bAUTO_INCREMENT\b", rest, re.IGNORECASE)),
        raw_definition=definition,
    )


def _extract_data_type(rest: str) -> str:
    tokens = rest.split()
    if not tokens:
        return ""
    data_type = tokens[0]
    if len(tokens) > 1 and tokens[1].upper() == "UNSIGNED":
        data_type = f"{data_type} UNSIGNED"
    return data_type.upper()


def _parse_index(definition: str) -> IndexSchema:
    match = re.match(
        r"(?P<unique>UNIQUE\s+)?(?:KEY|INDEX)\s+(?P<name>`[^`]+`|[A-Za-z_][\w$]*)?\s*\((?P<columns>[^)]+)\)",
        definition,
        re.IGNORECASE,
    )
    if not match:
        return IndexSchema(name="<unknown>", raw_definition=definition)
    return IndexSchema(
        name=_normalize_identifier(match.group("name") or "<unnamed>"),
        columns=_normalize_column_list(match.group("columns")),
        unique=bool(match.group("unique")),
        raw_definition=definition,
    )


def _parse_constraint(definition: str) -> ConstraintSchema:
    match = re.search(
        r"(?:CONSTRAINT\s+(?P<name>`[^`]+`|[A-Za-z_][\w$]*)\s+)?FOREIGN\s+KEY\s*"
        r"\((?P<columns>[^)]+)\)\s+REFERENCES\s+(?P<table>`[^`]+`|[A-Za-z_][\w$\.]*)\s*"
        r"\((?P<ref_columns>[^)]+)\)",
        definition,
        re.IGNORECASE,
    )
    if not match:
        return ConstraintSchema(constraint_type="unknown", raw_definition=definition)
    return ConstraintSchema(
        name=_normalize_identifier(match.group("name")) if match.group("name") else None,
        constraint_type="foreign_key",
        columns=_normalize_column_list(match.group("columns")),
        referenced_table=_normalize_identifier(match.group("table")),
        referenced_columns=_normalize_column_list(match.group("ref_columns")),
        raw_definition=definition,
    )


def _parse_views(sql: str) -> List[ViewSchema]:
    views: List[ViewSchema] = []
    pattern = re.compile(
        r"\bCREATE\s+(?:OR\s+REPLACE\s+)?VIEW\s+(?P<name>`[^`]+`|[A-Za-z_][\w$\.]*)\s+AS\s+"
        r"(?P<query>.*?)(?=;\s*(?:CREATE|DELIMITER|$))",
        re.IGNORECASE | re.DOTALL,
    )
    for match in pattern.finditer(sql):
        views.append(
            ViewSchema(
                name=_normalize_identifier(match.group("name")),
                query=match.group("query").strip(),
                raw_definition=match.group(0).strip(),
            )
        )
    return views


def _parse_routines(sql: str) -> List[RoutineSchema]:
    routines: List[RoutineSchema] = []
    pattern = re.compile(
        r"\bCREATE\s+(?P<type>PROCEDURE|FUNCTION)\s+(?P<name>`[^`]+`|[A-Za-z_][\w$\.]*)\b"
        r"(?P<body>.*?)(?=\bDELIMITER\s*;|\bCREATE\s+(?:TABLE|VIEW|PROCEDURE|FUNCTION)\b|$)",
        re.IGNORECASE | re.DOTALL,
    )
    for match in pattern.finditer(sql):
        routines.append(
            RoutineSchema(
                name=_normalize_identifier(match.group("name")),
                routine_type=match.group("type").lower(),
                raw_definition=match.group(0).strip(),
            )
        )
    return routines


def _split_sql_items(body: str) -> List[str]:
    items: List[str] = []
    start = 0
    depth = 0
    quote: Optional[str] = None
    i = 0
    while i < len(body):
        char = body[i]
        if quote:
            if char == quote and body[i - 1 : i] != "\\":
                quote = None
        elif char in {"'", '"', "`"}:
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == "," and depth == 0:
            items.append(body[start:i].strip())
            start = i + 1
        i += 1
    tail = body[start:].strip()
    if tail:
        items.append(tail)
    return items


def _find_matching_paren(sql: str, open_index: int) -> int:
    depth = 0
    quote: Optional[str] = None
    for i in range(open_index, len(sql)):
        char = sql[i]
        if quote:
            if char == quote and sql[i - 1 : i] != "\\":
                quote = None
            continue
        if char in {"'", '"', "`"}:
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _match_option(options: str, pattern: str) -> Optional[str]:
    match = re.search(pattern, options, re.IGNORECASE)
    return match.group(1) if match else None


def _normalize_identifier(identifier: str) -> str:
    text = identifier.strip().rstrip(";")
    if "." in text:
        text = text.split(".")[-1]
    return text.strip("`\"[] ")


def _normalize_column_list(columns: str) -> List[str]:
    return [_normalize_identifier(column.strip()) for column in columns.split(",") if column.strip()]


def _extract_columns_from_parentheses(definition: str) -> List[str]:
    match = re.search(r"\((?P<columns>[^)]+)\)", definition)
    if not match:
        return []
    return _normalize_column_list(match.group("columns"))


def _mark_primary_columns(table: TableSchema, columns: List[str]) -> None:
    column_set = set(columns)
    for column in table.columns:
        if column.name in column_set:
            column.primary_key = True


def _add_risky_feature(catalog: SchemaCatalog, feature: str, location: str) -> None:
    catalog.risky_features.setdefault(feature, [])
    if location not in catalog.risky_features[feature]:
        catalog.risky_features[feature].append(location)


def _collect_global_risky_features(sql: str, catalog: SchemaCatalog) -> None:
    for feature, matcher in RISKY_FEATURES.items():
        if matcher.search(sql):
            catalog.risky_features.setdefault(feature, [])


def _flatten_risky_features(features: dict[str, list[str]]) -> List[str]:
    return sorted(feature for feature, locations in features.items() if locations or feature in RISKY_FEATURES)
