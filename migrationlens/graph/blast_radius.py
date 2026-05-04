from __future__ import annotations

import hashlib
from typing import Iterable, Tuple

import networkx as nx

from migrationlens.models import Finding, GraphEdge, GraphNode, ScanResult, Touchpoint


def build_blast_radius_graph(scan_result: ScanResult) -> Tuple[list[GraphNode], list[GraphEdge]]:
    graph = nx.DiGraph()

    touchpoint_lookup = _touchpoint_lookup(scan_result.touchpoints)
    for touchpoint in scan_result.touchpoints:
        file_id = f"file:{touchpoint.file_path}"
        function_id = f"function:{touchpoint.file_path}:{touchpoint.function_name or '<module>'}"
        query_id = f"query:{touchpoint.file_path}:{touchpoint.line_number}:{_short_hash(touchpoint.source_text)}"
        graph.add_node(file_id, label=_short_file(touchpoint.file_path), type="file")
        graph.add_node(function_id, label=touchpoint.function_name or "<module>", type="function")
        graph.add_node(query_id, label=f"line {touchpoint.line_number}", type="query")
        graph.add_edge(file_id, function_id, relationship="contains")
        graph.add_edge(function_id, query_id, relationship="executes")
        for table in touchpoint.metadata.get("detected_tables", []) or []:
            table_id = f"table:{table}"
            graph.add_node(table_id, label=table, type="table")
            graph.add_edge(query_id, table_id, relationship="touches")

    for finding in scan_result.findings:
        query_key = (finding.file_path, finding.line_number)
        touchpoint = touchpoint_lookup.get(query_key)
        source_text = touchpoint.source_text if touchpoint else finding.pattern_text
        query_id = f"query:{finding.file_path}:{finding.line_number}:{_short_hash(source_text)}"
        finding_id = f"finding:{finding.rule_id}:{finding.file_path}:{finding.line_number}:{_short_hash(finding.pattern_text)}"
        fix_id = f"fix:{finding.rule_id}:{finding.file_path}:{finding.line_number}"
        graph.add_node(
            finding_id,
            label=finding.rule_id,
            type="finding",
            risk_score=finding.risk_score,
            severity=finding.severity,
        )
        graph.add_node(fix_id, label=finding.suggested_fix[:40], type="fix")
        graph.add_edge(query_id, finding_id, relationship="has_finding")
        graph.add_edge(finding_id, fix_id, relationship="proposes")
        for table in finding.touched_tables:
            table_id = f"table:{table}"
            graph.add_node(table_id, label=table, type="table")
            graph.add_edge(query_id, table_id, relationship="touches")
            graph.add_edge(finding_id, table_id, relationship="depends_on")
        for column in finding.touched_columns:
            table, column_name = _split_column(column)
            table_id = f"table:{table}"
            column_id = f"column:{column}"
            graph.add_node(table_id, label=table, type="table")
            graph.add_node(column_id, label=column, type="column")
            graph.add_edge(table_id, column_id, relationship="has_column")
            graph.add_edge(query_id, column_id, relationship="accesses")
            graph.add_edge(finding_id, column_id, relationship="depends_on")
        for routine in finding.touched_routines:
            routine_id = f"routine:{routine}"
            graph.add_node(routine_id, label=routine, type="routine")
            graph.add_edge(query_id, routine_id, relationship="calls")
            graph.add_edge(finding_id, routine_id, relationship="depends_on")

    nodes = [
        GraphNode(
            id=node_id,
            label=str(attrs.get("label", node_id)),
            type=str(attrs.get("type", "unknown")),
            risk_score=attrs.get("risk_score"),
            metadata={key: value for key, value in attrs.items() if key not in {"label", "type", "risk_score"}},
        )
        for node_id, attrs in graph.nodes(data=True)
    ]
    edges = [
        GraphEdge(source=source, target=target, relationship=str(attrs.get("relationship", "related")))
        for source, target, attrs in graph.edges(data=True)
    ]
    return nodes, edges


def graph_to_networkx(nodes: Iterable[GraphNode], edges: Iterable[GraphEdge]) -> nx.DiGraph:
    graph = nx.DiGraph()
    for node in nodes:
        graph.add_node(node.id, label=node.label, type=node.type, risk_score=node.risk_score)
    for edge in edges:
        graph.add_edge(edge.source, edge.target, relationship=edge.relationship)
    return graph


def _touchpoint_lookup(touchpoints: Iterable[Touchpoint]) -> dict[tuple[str, int], Touchpoint]:
    return {(tp.file_path, tp.line_number): tp for tp in touchpoints}


def _short_hash(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:8]


def _short_file(path: str) -> str:
    return path.replace("\\", "/").split("/")[-1]


def _split_column(column: str) -> tuple[str, str]:
    if "." not in column:
        return "<unknown>", column
    table, column_name = column.split(".", 1)
    return table, column_name
