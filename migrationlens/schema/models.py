from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ColumnSchema(BaseModel):
    name: str
    data_type: str
    nullable: bool = True
    default: Optional[str] = None
    primary_key: bool = False
    auto_increment: bool = False
    raw_definition: str = ""


class IndexSchema(BaseModel):
    name: str
    columns: List[str] = Field(default_factory=list)
    unique: bool = False
    primary: bool = False
    raw_definition: str = ""


class ConstraintSchema(BaseModel):
    name: Optional[str] = None
    constraint_type: str
    columns: List[str] = Field(default_factory=list)
    referenced_table: Optional[str] = None
    referenced_columns: List[str] = Field(default_factory=list)
    raw_definition: str = ""


class TableSchema(BaseModel):
    name: str
    columns: List[ColumnSchema] = Field(default_factory=list)
    indexes: List[IndexSchema] = Field(default_factory=list)
    constraints: List[ConstraintSchema] = Field(default_factory=list)
    engine: Optional[str] = None
    charset: Optional[str] = None
    raw_options: str = ""


class RoutineSchema(BaseModel):
    name: str
    routine_type: str = "procedure"
    raw_definition: str = ""


class ViewSchema(BaseModel):
    name: str
    query: str = ""
    raw_definition: str = ""


class SchemaCatalog(BaseModel):
    source_path: Optional[str] = None
    source_type: str = "ddl"
    dsn_configured: bool = False
    dsn_masked: str = ""
    connection_success: bool = False
    tables: List[TableSchema] = Field(default_factory=list)
    views: List[ViewSchema] = Field(default_factory=list)
    routines: List[RoutineSchema] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    risky_features: Dict[str, List[str]] = Field(default_factory=dict)

    @property
    def total_columns(self) -> int:
        return sum(len(table.columns) for table in self.tables)

    def summary(self) -> Dict[str, object]:
        return {
            "source_path": self.source_path,
            "schema_source": self.source_type,
            "dsn_configured": self.dsn_configured,
            "dsn_masked": self.dsn_masked,
            "connection_success": self.connection_success,
            "tables": len(self.tables),
            "columns": self.total_columns,
            "views": len(self.views),
            "routines": len(self.routines),
            "table_names": [table.name for table in self.tables],
            "view_names": [view.name for view in self.views],
            "routine_names": [routine.name for routine in self.routines],
            "risky_features": self.risky_features,
            "warnings": self.warnings,
        }
