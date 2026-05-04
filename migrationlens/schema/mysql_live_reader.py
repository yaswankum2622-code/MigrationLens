from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit

from sqlalchemy import create_engine, text

from migrationlens.schema.models import (
    ColumnSchema,
    ConstraintSchema,
    IndexSchema,
    RoutineSchema,
    SchemaCatalog,
    TableSchema,
    ViewSchema,
)


def read_mysql_live_schema(dsn: str | None = None) -> SchemaCatalog:
    raw_dsn = dsn or os.getenv("MIGRATIONLENS_MYSQL_DSN", "")
    catalog = SchemaCatalog(
        source_path="<live mysql>",
        source_type="live",
        dsn_configured=bool(raw_dsn),
        dsn_masked=mask_mysql_dsn(raw_dsn),
    )
    if not raw_dsn:
        catalog.warnings.append("MIGRATIONLENS_MYSQL_DSN is not configured; live MySQL schema introspection was skipped.")
        return catalog

    try:
        engine = create_engine(raw_dsn, pool_pre_ping=True, connect_args={"connect_timeout": 3})
        with engine.connect() as connection:
            database = connection.execute(text("SELECT DATABASE()")).scalar()
            if not database:
                catalog.warnings.append("Live MySQL connection did not return a selected database.")
                return catalog
            catalog.connection_success = True
            catalog.tables = _load_tables(connection, database)
            _load_columns(connection, database, catalog)
            _load_indexes(connection, database, catalog)
            _load_foreign_keys(connection, database, catalog)
            catalog.views = _load_views(connection, database)
            catalog.routines = _load_routines(connection, database)
            _collect_live_risky_features(catalog)
    except Exception as exc:  # noqa: BLE001 - live introspection must not break scans.
        catalog.connection_success = False
        catalog.warnings.append(f"Live MySQL schema introspection failed: {_mask_error(_clean_error(exc), raw_dsn)}")
    return catalog


def write_mysql_live_reader_audit(catalog: SchemaCatalog, out_dir: str | Path = "reports") -> Path:
    out_path = Path(out_dir) / "mysql_live_reader_audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# MySQL Live Reader Audit",
        "",
        f"- Schema source used: {catalog.source_type}",
        f"- DSN configured: {catalog.dsn_configured}",
        f"- DSN masked: `{catalog.dsn_masked or '<not configured>'}`",
        f"- Connection success: {catalog.connection_success}",
        f"- Tables count: {len(catalog.tables)}",
        f"- Columns count: {catalog.total_columns}",
        f"- Views count: {len(catalog.views)}",
        f"- Routines count: {len(catalog.routines)}",
        "",
        "## Warnings",
        "",
    ]
    if catalog.warnings:
        lines.extend(f"- {warning}" for warning in catalog.warnings)
    else:
        lines.append("- None.")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def mask_mysql_dsn(dsn: str) -> str:
    if not dsn:
        return ""
    try:
        parts = urlsplit(dsn)
    except Exception:
        return "<invalid dsn>"
    user = parts.username or ""
    host = parts.hostname or ""
    port = f":{parts.port}" if parts.port else ""
    database = parts.path or ""
    auth = f"{user}:***@" if user else ""
    return f"{parts.scheme}://{auth}{host}{port}{database}"


def _load_tables(connection, database: str) -> list[TableSchema]:
    rows = connection.execute(
        text(
            """
            SELECT TABLE_NAME, ENGINE, TABLE_COLLATION
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = :database AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
            """
        ),
        {"database": database},
    ).mappings()
    return [
        TableSchema(
            name=row["TABLE_NAME"],
            engine=row.get("ENGINE"),
            charset=_charset_from_collation(row.get("TABLE_COLLATION")),
        )
        for row in rows
    ]


def _load_columns(connection, database: str, catalog: SchemaCatalog) -> None:
    table_map = {table.name: table for table in catalog.tables}
    rows = connection.execute(
        text(
            """
            SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT,
                   COLUMN_KEY, EXTRA
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = :database
            ORDER BY TABLE_NAME, ORDINAL_POSITION
            """
        ),
        {"database": database},
    ).mappings()
    for row in rows:
        table = table_map.get(row["TABLE_NAME"])
        if table is None:
            continue
        table.columns.append(
            ColumnSchema(
                name=row["COLUMN_NAME"],
                data_type=str(row.get("COLUMN_TYPE") or "").upper(),
                nullable=str(row.get("IS_NULLABLE", "YES")).upper() == "YES",
                default=None if row.get("COLUMN_DEFAULT") is None else str(row.get("COLUMN_DEFAULT")),
                primary_key=row.get("COLUMN_KEY") == "PRI",
                auto_increment="auto_increment" in str(row.get("EXTRA") or "").lower(),
                raw_definition=str(row),
            )
        )


def _load_indexes(connection, database: str, catalog: SchemaCatalog) -> None:
    table_map = {table.name: table for table in catalog.tables}
    rows = connection.execute(
        text(
            """
            SELECT TABLE_NAME, INDEX_NAME, COLUMN_NAME, NON_UNIQUE
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = :database
            ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX
            """
        ),
        {"database": database},
    ).mappings()
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        key = (row["TABLE_NAME"], row["INDEX_NAME"])
        grouped.setdefault(
            key,
            {
                "columns": [],
                "unique": row.get("NON_UNIQUE") == 0,
                "primary": row["INDEX_NAME"] == "PRIMARY",
            },
        )
        grouped[key]["columns"].append(row["COLUMN_NAME"])
    for (table_name, index_name), data in grouped.items():
        table = table_map.get(table_name)
        if table is not None:
            table.indexes.append(
                IndexSchema(
                    name=index_name,
                    columns=data["columns"],
                    unique=data["unique"],
                    primary=data["primary"],
                )
            )


def _load_foreign_keys(connection, database: str, catalog: SchemaCatalog) -> None:
    table_map = {table.name: table for table in catalog.tables}
    rows = connection.execute(
        text(
            """
            SELECT TABLE_NAME, CONSTRAINT_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME,
                   REFERENCED_COLUMN_NAME
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = :database AND REFERENCED_TABLE_NAME IS NOT NULL
            ORDER BY TABLE_NAME, CONSTRAINT_NAME, ORDINAL_POSITION
            """
        ),
        {"database": database},
    ).mappings()
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        key = (row["TABLE_NAME"], row["CONSTRAINT_NAME"])
        grouped.setdefault(
            key,
            {
                "columns": [],
                "referenced_table": row.get("REFERENCED_TABLE_NAME"),
                "referenced_columns": [],
            },
        )
        grouped[key]["columns"].append(row["COLUMN_NAME"])
        grouped[key]["referenced_columns"].append(row["REFERENCED_COLUMN_NAME"])
    for (table_name, constraint_name), data in grouped.items():
        table = table_map.get(table_name)
        if table is not None:
            table.constraints.append(
                ConstraintSchema(
                    name=constraint_name,
                    constraint_type="foreign_key",
                    columns=data["columns"],
                    referenced_table=data["referenced_table"],
                    referenced_columns=data["referenced_columns"],
                )
            )


def _load_views(connection, database: str) -> list[ViewSchema]:
    rows = connection.execute(
        text(
            """
            SELECT TABLE_NAME, VIEW_DEFINITION
            FROM information_schema.VIEWS
            WHERE TABLE_SCHEMA = :database
            ORDER BY TABLE_NAME
            """
        ),
        {"database": database},
    ).mappings()
    return [
        ViewSchema(name=row["TABLE_NAME"], query=row.get("VIEW_DEFINITION") or "", raw_definition=row.get("VIEW_DEFINITION") or "")
        for row in rows
    ]


def _load_routines(connection, database: str) -> list[RoutineSchema]:
    rows = connection.execute(
        text(
            """
            SELECT ROUTINE_NAME, ROUTINE_TYPE, ROUTINE_DEFINITION
            FROM information_schema.ROUTINES
            WHERE ROUTINE_SCHEMA = :database
            ORDER BY ROUTINE_NAME
            """
        ),
        {"database": database},
    ).mappings()
    return [
        RoutineSchema(
            name=row["ROUTINE_NAME"],
            routine_type=str(row.get("ROUTINE_TYPE") or "procedure").lower(),
            raw_definition=row.get("ROUTINE_DEFINITION") or "",
        )
        for row in rows
    ]


def _collect_live_risky_features(catalog: SchemaCatalog) -> None:
    for table in catalog.tables:
        if table.engine and table.engine.lower() == "innodb":
            _add_risky_feature(catalog, "ENGINE=InnoDB", table.name)
        if table.charset and table.charset.lower() == "utf8mb4":
            _add_risky_feature(catalog, "DEFAULT CHARSET=utf8mb4", table.name)
        for column in table.columns:
            data_type = column.data_type.upper()
            location = f"{table.name}.{column.name}"
            if column.auto_increment:
                _add_risky_feature(catalog, "AUTO_INCREMENT", location)
            if data_type.startswith("TINYINT(1)"):
                _add_risky_feature(catalog, "TINYINT(1)", location)
            if data_type.startswith("ENUM"):
                _add_risky_feature(catalog, "ENUM", location)
            if data_type.startswith("JSON"):
                _add_risky_feature(catalog, "JSON", location)


def _add_risky_feature(catalog: SchemaCatalog, feature: str, location: str) -> None:
    catalog.risky_features.setdefault(feature, [])
    if location not in catalog.risky_features[feature]:
        catalog.risky_features[feature].append(location)


def _charset_from_collation(collation: str | None) -> str | None:
    if not collation:
        return None
    return collation.split("_", 1)[0]


def _clean_error(error: object) -> str:
    text = str(error).replace("\n", " ")
    return " ".join(text.split())[:300]


def _mask_error(message: str, raw_dsn: str) -> str:
    if not raw_dsn:
        return message
    masked = message.replace(raw_dsn, mask_mysql_dsn(raw_dsn))
    try:
        password = urlsplit(raw_dsn).password
    except Exception:
        password = None
    if password:
        masked = masked.replace(password, "***")
    return masked
