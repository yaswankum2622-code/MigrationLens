from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Touchpoint(BaseModel):
    file_path: str
    line_number: int
    function_name: Optional[str] = None
    touchpoint_type: str
    source_text: str
    context: str = ""
    confidence: float = 1.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RuleDefinition(BaseModel):
    rule_id: str
    name: str
    category: str
    severity: str
    risk_level: str
    pattern: str
    match_type: str
    explanation: str
    postgres_fix: str
    base_score: int
    confidence: float
    references: List[str] = Field(default_factory=list)
    test_fixtures: List["RuleTestFixture"] = Field(default_factory=list)
    source_dialect: Optional[str] = None


class RuleTestFixture(BaseModel):
    name: str
    input: str
    expected_finding: bool


class FixSuggestion(BaseModel):
    rule_id: str
    original: str
    suggested_fix: str
    explanation: str
    confidence: float


class ValidationResult(BaseModel):
    status: str
    message: str = ""
    dialect: str = "postgres"
    mode: str = "sqlglot"
    postgres_sandbox_available: bool = False
    postgres_sandbox_used: bool = False
    warnings: List[str] = Field(default_factory=list)


class Finding(BaseModel):
    rule_id: str
    file_path: str
    line_number: int
    function_name: Optional[str] = None
    category: str
    severity: str
    risk_level: str
    risk_score: int
    confidence: float
    pattern_text: str
    message: str
    explanation: str
    suggested_fix: str
    validation_status: str = "NOT_VALIDATED"
    touchpoint_type: str = ""
    touched_tables: List[str] = Field(default_factory=list)
    touched_columns: List[str] = Field(default_factory=list)
    touched_routines: List[str] = Field(default_factory=list)
    schema_mapping_confidence: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    risk_score: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source: str
    target: str
    relationship: str


class ReadinessSummary(BaseModel):
    score: float
    status: str
    total_findings: int
    severity_counts: Dict[str, int]
    dynamic_sql_findings: int = 0
    stored_proc_findings: int = 0
    validated_fixes_ratio: float = 0.0


class ScanResult(BaseModel):
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    code_path: str
    files_scanned: int
    schema_summary: Dict[str, Any] = Field(default_factory=dict)
    schema_impact_summary: Dict[str, Any] = Field(default_factory=dict)
    validation_summary: Dict[str, Any] = Field(default_factory=dict)
    llm_summary: Dict[str, Any] = Field(default_factory=dict)
    security_summary: Dict[str, Any] = Field(default_factory=dict)
    storage_summary: Dict[str, Any] = Field(default_factory=dict)
    touchpoints: List[Touchpoint] = Field(default_factory=list)
    findings: List[Finding] = Field(default_factory=list)
    readiness: Optional[ReadinessSummary] = None
    graph_nodes: List[GraphNode] = Field(default_factory=list)
    graph_edges: List[GraphEdge] = Field(default_factory=list)
    report_paths: Dict[str, str] = Field(default_factory=dict)


def model_to_dict(model: BaseModel) -> Dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json")
    return model.dict()
