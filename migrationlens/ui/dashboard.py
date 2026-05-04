from __future__ import annotations

from collections import Counter
from pathlib import Path
from time import perf_counter
from typing import Any

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from migrationlens.benchmark import BenchmarkResult, evaluate_benchmark, load_expected_findings
from migrationlens.cli import run_scan
from migrationlens.graph.blast_radius import graph_to_networkx
from migrationlens.models import Finding, GraphEdge, GraphNode, ScanResult
from migrationlens.rules.engine import RuleEngine
from migrationlens.security.redactor import SecurityAuditResult, audit_path


REPORT_PATH = Path("reports")
PROCESS_STEPS = [
    "Repo Scan",
    "Code Parser",
    "SQL Parser",
    "YAML Rules",
    "Schema Mapping",
    "Fix Validation",
    "Blast-Radius Graph",
    "Reports / SARIF",
]

DEMOS = {
    "MySQL / Sakila Python demo": {
        "path": Path("data/demo_sakila/app"),
        "schema_file": Path("data/demo_sakila/schema/sakila-schema.sql"),
        "expected": Path("data/benchmark/expected_findings.json"),
        "out_dir": REPORT_PATH,
        "preview": False,
        "status_label": "Primary baseline",
        "support_note": "Full local showcase path. This demo is intentionally risky and should score low.",
        "description": "Full local showcase path. This demo is intentionally risky and should score low.",
    },
    "Oracle deterministic demo": {
        "path": Path("data/demo_oracle_preview"),
        "expected": Path("data/benchmark/oracle_expected_findings.json"),
        "out_dir": REPORT_PATH / "oracle_preview",
        "preview": True,
        "status_label": "Deterministic static detection",
        "support_note": "Static Oracle risk detection only. This is not automated Oracle migration.",
        "description": "Deterministic Oracle risk detection only. This is not automated Oracle migration.",
    },
    "MongoDB deterministic demo": {
        "path": Path("data/demo_mflix_preview"),
        "expected": Path("data/benchmark/mongo_expected_findings.json"),
        "out_dir": REPORT_PATH / "mflix_preview",
        "preview": True,
        "status_label": "Deterministic static detection",
        "support_note": "Static pymongo-style risk detection only. This is not automated MongoDB migration.",
        "description": "Deterministic MongoDB risk detection only. This is not automated MongoDB migration.",
    },
    "Java JDBC / Hibernate demo": {
        "path": Path("data/demo_java_app"),
        "expected": Path("data/benchmark/java_expected_findings.json"),
        "out_dir": REPORT_PATH / "java_preview",
        "preview": True,
        "status_label": "Deterministic text scanner",
        "support_note": "No Java runtime required. This is a static text scanner, not a compiler frontend.",
        "description": "Deterministic Java static scanner. No Java runtime required.",
    },
    "Node / TypeScript demo": {
        "path": Path("data/demo_node_app"),
        "expected": Path("data/benchmark/node_expected_findings.json"),
        "out_dir": REPORT_PATH / "node_preview",
        "preview": True,
        "status_label": "Deterministic text scanner",
        "support_note": "No Node runtime required. This is a static text scanner for Prisma and Sequelize patterns.",
        "description": "Deterministic Node and TypeScript static scanner. No Node runtime required.",
    },
    "C# / EF Core demo": {
        "path": Path("data/demo_csharp_app"),
        "expected": Path("data/benchmark/csharp_expected_findings.json"),
        "out_dir": REPORT_PATH / "csharp_preview",
        "preview": True,
        "status_label": "Deterministic text scanner",
        "support_note": "No .NET runtime required. This is a static text scanner for EF Core raw SQL patterns.",
        "description": "Deterministic C# static scanner. No .NET runtime required.",
    },
}


def main() -> None:
    st.set_page_config(page_title="MigrationLens", page_icon="ML", layout="wide")
    _inject_styles()
    _init_state()

    demos = get_available_demos()
    selected_demo = st.selectbox("Demo Selector", list(demos.keys()))
    config = demos[selected_demo]

    _render_hero()
    _render_process_flow()
    _render_demo_header(selected_demo, config)

    rule_count = len(RuleEngine().rules)
    benchmark_target = len(load_expected_findings(config["expected"])) if config.get("expected") else 0
    controls = st.columns([1.3, 1.2, 1.2, 1.3])
    controls[0].metric("Available demos", len(demos))
    controls[1].metric("Rules", rule_count)
    controls[2].metric("Fixture pairs", rule_count)
    controls[3].metric("Benchmark target", benchmark_target)

    if st.button("Run Scan", type="primary", use_container_width=True):
        _run_selected_demo(selected_demo, config)

    payload = st.session_state.get("scan_payload")
    if not payload:
        st.info("Run a local demo scan to populate findings, benchmark, security, graph, and export panels.")
        return

    if payload.get("demo_name") != selected_demo:
        st.caption(f"Showing the latest completed scan for `{payload.get('demo_name')}`.")

    if payload.get("scan_error"):
        st.error(payload["scan_error"])
        return

    result: ScanResult = payload["scan_result"]
    benchmark_result: BenchmarkResult | None = payload.get("benchmark_result")
    security_result: SecurityAuditResult | None = payload.get("security_result")
    warnings = payload.get("warnings", [])

    if payload.get("completed_message"):
        st.success(payload["completed_message"])
    for warning in warnings:
        st.warning(warning)

    _render_kpis(result)

    overview_tab, findings_tab, graph_tab, exports_tab = st.tabs(
        ["Overview", "Findings", "Blast Radius", "Exports"]
    )

    with overview_tab:
        _render_readiness_and_severity(result, selected_demo)
        _render_validation_and_benchmark(result, benchmark_result)
        _render_schema_impact_and_security(result, security_result)

    with findings_tab:
        _render_findings_table(result)
        _render_finding_details(result)

    with graph_tab:
        _render_graph_section(result.graph_nodes, result.graph_edges)

    with exports_tab:
        _render_export_section(result, benchmark_result, security_result)


def get_available_demos() -> dict[str, dict[str, Any]]:
    return {
        name: config
        for name, config in DEMOS.items()
        if Path(config["path"]).exists()
    }


def build_findings_frame(result: ScanResult) -> pd.DataFrame:
    rows = []
    for finding in sorted(result.findings, key=lambda item: (-item.risk_score, item.file_path, item.line_number)):
        rows.append(
            {
                "severity": finding.severity,
                "rule_id": finding.rule_id,
                "file": Path(finding.file_path).name,
                "line": finding.line_number,
                "category": finding.category,
                "risk_score": finding.risk_score,
                "validation_status": finding.validation_status,
                "touched_tables": ", ".join(finding.touched_tables) or "-",
                "touched_columns": ", ".join(finding.touched_columns[:4]) or "-",
            }
        )
    return pd.DataFrame(rows)


def summarize_security_audit(result: SecurityAuditResult | None) -> dict[str, Any]:
    if result is None:
        return {
            "release_gate_passed": False,
            "real_secret_count": 0,
            "needs_review_count": 0,
            "scanned_file_count": 0,
        }
    return {
        "release_gate_passed": result.release_gate_passed,
        "real_secret_count": result.real_secret_count,
        "needs_review_count": result.needs_review_count,
        "scanned_file_count": result.scanned_file_count,
    }


def render_pr_comment_summary_payload(result: ScanResult, benchmark_result: BenchmarkResult | None = None) -> dict[str, Any]:
    severity_counts = Counter(finding.severity.lower() for finding in result.findings)
    payload = {
        "findings_count": len(result.findings),
        "readiness_score": result.readiness.score if result.readiness else None,
        "readiness_status": result.readiness.status if result.readiness else None,
        "critical": severity_counts["critical"],
        "high": severity_counts["high"],
        "medium": severity_counts["medium"],
        "low": severity_counts["low"],
    }
    if benchmark_result is not None:
        payload["benchmark_recall"] = benchmark_result.recall_percentage
        payload["benchmark_false_positive_rate"] = benchmark_result.false_positive_percentage
    return payload


def _init_state() -> None:
    st.session_state.setdefault("scan_payload", None)


def _run_selected_demo(demo_name: str, config: dict[str, Any]) -> None:
    warnings: list[str] = []
    started = perf_counter()
    try:
        with st.spinner(f"Scanning {demo_name}..."):
            result = run_scan(
                config["path"],
                config["out_dir"],
                schema_file=config.get("schema_file"),
                validation_mode="sqlglot",
            )
            benchmark_result = _run_benchmark(config, warnings)
            security_result = _run_security_audit(warnings)
    except Exception as exc:  # noqa: BLE001 - keep Streamlit error surface clean.
        st.session_state["scan_payload"] = {
            "demo_name": demo_name,
            "scan_error": f"Scan failed for `{demo_name}`. {exc}",
        }
        return

    duration = perf_counter() - started
    st.session_state["scan_payload"] = {
        "demo_name": demo_name,
        "scan_result": result,
        "benchmark_result": benchmark_result,
        "security_result": security_result,
        "warnings": warnings,
        "completed_message": f"Completed `{demo_name}` in {duration:.2f}s.",
    }


def _run_benchmark(config: dict[str, Any], warnings: list[str]) -> BenchmarkResult | None:
    expected = config.get("expected")
    if not expected or not Path(expected).exists():
        warnings.append("No benchmark file is configured for the selected demo.")
        return None
    out_path = Path(config["out_dir"]) / "benchmark_latest.md"
    try:
        return evaluate_benchmark(config["path"], expected, out_path)
    except Exception as exc:  # noqa: BLE001 - benchmark is informative, not fatal for UI.
        warnings.append(f"Benchmark check was skipped: {exc}")
        return None


def _run_security_audit(warnings: list[str]) -> SecurityAuditResult | None:
    try:
        return audit_path(Path("."))
    except Exception as exc:  # noqa: BLE001 - keep dashboard scan flow alive.
        warnings.append(f"Security audit summary is unavailable: {exc}")
        return None


def _render_hero() -> None:
    st.markdown(
        """
        <div class="ml-hero">
          <div class="ml-kicker">MigrationLens</div>
          <h1>PostgreSQL Migration-Risk Linter</h1>
          <p>Semgrep-style static analysis for database migrations.</p>
          <p class="ml-subtle">Scans application code, maps blast radius, validates fixes, and exports Markdown, JSON, and SARIF without changing the baseline scanner path.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_process_flow() -> None:
    st.markdown("### Process Flow")
    columns = st.columns(len(PROCESS_STEPS) * 2 - 1)
    for index, step in enumerate(PROCESS_STEPS):
        columns[index * 2].markdown(f"<div class='ml-flow-step'>{step}</div>", unsafe_allow_html=True)
        if index < len(PROCESS_STEPS) - 1:
            columns[index * 2 + 1].markdown("<div class='ml-flow-arrow'>&rarr;</div>", unsafe_allow_html=True)


def _render_demo_header(demo_name: str, config: dict[str, Any]) -> None:
    st.markdown("### Demo")
    left, right = st.columns([3, 2])
    left.markdown(f"**{demo_name}**")
    left.caption(config["support_note"])
    right.markdown(f"<div class='ml-status-pill'>{config['status_label']}</div>", unsafe_allow_html=True)


def _render_kpis(result: ScanResult) -> None:
    counts = Counter(finding.severity.lower() for finding in result.findings)
    validation = result.validation_summary or {}
    top = st.columns(8)
    top[0].metric("Files scanned", result.files_scanned)
    top[1].metric("Touchpoints", len(result.touchpoints))
    top[2].metric("Findings", len(result.findings))
    top[3].metric("Critical", counts["critical"])
    top[4].metric("High", counts["high"])
    top[5].metric("Medium", counts["medium"])
    top[6].metric("Readiness", result.readiness.score if result.readiness else "n/a")
    top[7].metric("Validated", validation.get("validated_count", 0))

    bottom = st.columns(3)
    bottom[0].metric("Needs review", validation.get("needs_review_count", 0))
    bottom[1].metric("Failed validation", validation.get("failed_count", 0))
    bottom[2].metric("Validation mode", validation.get("validation_mode", "n/a"))


def _render_readiness_and_severity(result: ScanResult, demo_name: str) -> None:
    left, right = st.columns([1.2, 1.1])
    with left:
        st.markdown("### Migration Readiness")
        readiness = result.readiness
        if readiness is None:
            st.info("Readiness score is unavailable.")
        else:
            st.markdown(
                f"""
                <div class="ml-panel">
                  <div class="ml-score">{readiness.score}</div>
                  <div class="ml-score-label">{readiness.status}</div>
                  <div class="ml-subtle">The selected demo is intentionally designed to surface migration risk. Low scores on the Sakila baseline are expected and useful.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if "Sakila" in demo_name:
                st.caption("This demo intentionally contains MySQL-specific risks, so the low score is expected.")

    with right:
        st.markdown("### Severity Breakdown")
        st.plotly_chart(_build_severity_chart(result), use_container_width=True)


def _render_validation_and_benchmark(result: ScanResult, benchmark_result: BenchmarkResult | None) -> None:
    left, right = st.columns(2)
    with left:
        st.markdown("### Validation Summary")
        validation = result.validation_summary or {}
        rows = [
            {"Metric": "Validation mode", "Value": validation.get("validation_mode", "n/a")},
            {"Metric": "Validated count", "Value": validation.get("validated_count", 0)},
            {"Metric": "Needs review count", "Value": validation.get("needs_review_count", 0)},
            {"Metric": "Failed count", "Value": validation.get("failed_count", 0)},
            {"Metric": "Postgres sandbox used", "Value": validation.get("postgres_sandbox_used", False)},
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with right:
        st.markdown("### Benchmark")
        if benchmark_result is None:
            st.info("Benchmark evidence is unavailable for this demo.")
        else:
            rows = [
                {"Metric": "Recall", "Value": f"{benchmark_result.recall_percentage}%"},
                {"Metric": "False-positive rate", "Value": f"{benchmark_result.false_positive_percentage}%"},
                {"Metric": "Expected findings", "Value": benchmark_result.expected_count},
                {"Metric": "Actual findings", "Value": benchmark_result.actual_count},
                {"Metric": "Benchmark result", "Value": "PASS" if benchmark_result.passed else "FAIL"},
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def _render_schema_impact_and_security(result: ScanResult, security_result: SecurityAuditResult | None) -> None:
    left, right = st.columns(2)
    with left:
        st.markdown("### Schema Impact Summary")
        impact = result.schema_impact_summary or {}
        if not impact:
            st.info("Schema impact is unavailable for this scan.")
        else:
            top_tables = _impact_lines(impact.get("top_touched_tables", []))
            top_columns = _impact_lines(impact.get("top_touched_columns", []))
            routines = _impact_lines(impact.get("touched_routines", []))
            st.markdown(
                "\n".join(
                    [
                        f"- Mapped findings: {impact.get('mapped_findings', 0)}",
                        f"- Unmapped findings: {impact.get('unmapped_findings', 0)}",
                        f"- Top touched tables: {top_tables}",
                        f"- Top touched columns: {top_columns}",
                        f"- Touched routines: {routines}",
                    ]
                )
            )

    with right:
        st.markdown("### Security")
        summary = summarize_security_audit(security_result)
        rows = [
            {"Metric": "Security release gate", "Value": "PASS" if summary["release_gate_passed"] else "FAIL"},
            {"Metric": "REAL_SECRET count", "Value": summary["real_secret_count"]},
            {"Metric": "NEEDS_REVIEW count", "Value": summary["needs_review_count"]},
            {"Metric": "Files scanned", "Value": summary["scanned_file_count"]},
            {"Metric": "Connection strings masked", "Value": _connection_strings_masked(result)},
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def _render_findings_table(result: ScanResult) -> None:
    st.markdown("### Findings Table")
    frame = build_findings_frame(result)
    if frame.empty:
        st.info("No findings were generated for this scan.")
        return
    st.dataframe(frame, use_container_width=True, hide_index=True)


def _render_finding_details(result: ScanResult) -> None:
    st.markdown("### Finding Detail Cards")
    if not result.findings:
        st.info("No finding details are available.")
        return

    for finding in sorted(result.findings, key=lambda item: (-item.risk_score, item.file_path, item.line_number)):
        title = f"{finding.severity.upper()} | {finding.rule_id} | {Path(finding.file_path).name}:{finding.line_number}"
        with st.expander(title):
            left, right = st.columns([1.5, 1])
            with left:
                st.caption("Risky pattern")
                st.code(finding.pattern_text, language="sql")
                st.caption("Explanation")
                st.write(finding.explanation)
                st.caption("Suggested PostgreSQL fix")
                st.code(finding.suggested_fix, language="sql")
            with right:
                st.markdown(
                    "\n".join(
                        [
                            f"- Validation status: `{finding.validation_status}`",
                            f"- Touched tables: {', '.join(finding.touched_tables) or 'None'}",
                            f"- Touched columns: {', '.join(finding.touched_columns) or 'None'}",
                            f"- Touched routines: {', '.join(finding.touched_routines) or 'None'}",
                            f"- Blast radius context: {_blast_radius_context(finding, result.graph_edges)}",
                        ]
                    )
                )


def _render_graph_section(nodes: list[GraphNode], edges: list[GraphEdge]) -> None:
    st.markdown("### Blast-Radius Graph")
    limited_nodes, limited_edges, trimmed = _limit_graph(nodes, edges)
    if trimmed:
        st.warning("The graph was trimmed to keep the dashboard readable.")
    figure = _plot_graph(limited_nodes, limited_edges)
    if not figure.data:
        st.warning("The graph is empty for this scan.")
    st.plotly_chart(figure, use_container_width=True)
    st.markdown("**Legend**")
    st.markdown(_legend_line(), unsafe_allow_html=True)


def _render_export_section(
    result: ScanResult,
    benchmark_result: BenchmarkResult | None,
    security_result: SecurityAuditResult | None,
) -> None:
    st.markdown("### Export Section")
    exports = {
        "Markdown report": result.report_paths.get("markdown"),
        "JSON report": result.report_paths.get("json"),
        "SARIF report": result.report_paths.get("sarif"),
        "Benchmark report": str(_benchmark_report_path_for_selected_demo()),
        "Security audit": str(Path("reports/security_redaction_audit.md")),
    }
    export_rows = [{"Artifact": name, "Path": path or "Unavailable"} for name, path in exports.items()]
    st.dataframe(pd.DataFrame(export_rows), use_container_width=True, hide_index=True)

    if result.report_paths:
        st.caption("Generated report paths are taken from the real scan output. No static placeholders are shown.")
    if benchmark_result is None:
        st.info("No benchmark report is available for this demo.")
    if security_result is None:
        st.info("No security audit summary is available for this session.")


def _build_severity_chart(result: ScanResult) -> go.Figure:
    counts = Counter(finding.severity.lower() for finding in result.findings)
    labels = ["critical", "high", "medium", "low"]
    values = [counts[label] for label in labels]
    figure = go.Figure(
        data=[
            go.Pie(
                labels=[label.title() for label in labels],
                values=values,
                hole=0.62,
                marker=dict(colors=["#ef4444", "#f97316", "#f59e0b", "#38bdf8"]),
                sort=False,
                textinfo="label+value",
            )
        ]
    )
    figure.update_layout(
        height=360,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return figure


def _plot_graph(nodes: list[GraphNode], edges: list[GraphEdge]) -> go.Figure:
    graph = graph_to_networkx(nodes, edges)
    if not graph.nodes:
        return go.Figure()

    pos = nx.spring_layout(graph, seed=11, k=0.75)
    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    for source, target in graph.edges():
        x0, y0 = pos[source]
        x1, y1 = pos[target]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=1, color="#475569"),
        hoverinfo="none",
        mode="lines",
        showlegend=False,
    )

    color_map = {
        "file": "#38bdf8",
        "function": "#22c55e",
        "query": "#f59e0b",
        "finding": "#ef4444",
        "fix": "#a855f7",
        "table": "#14b8a6",
        "column": "#0ea5e9",
        "routine": "#f97316",
    }
    node_x = []
    node_y = []
    labels = []
    colors = []
    sizes = []
    symbols = []
    for node_id, attrs in graph.nodes(data=True):
        x, y = pos[node_id]
        node_x.append(x)
        node_y.append(y)
        labels.append(f"{attrs.get('type')}: {attrs.get('label')}")
        node_type = attrs.get("type", "unknown")
        colors.append(color_map.get(node_type, "#cbd5e1"))
        risk = attrs.get("risk_score") or 0
        sizes.append(16 + min(20, risk / 5))
        symbols.append("diamond" if node_type == "finding" else "circle")

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=[label.split(": ", 1)[-1][:22] for label in labels],
        textposition="top center",
        hovertext=labels,
        hoverinfo="text",
        marker=dict(color=colors, size=sizes, symbol=symbols, line=dict(width=1, color="#0f172a")),
        showlegend=False,
    )

    figure = go.Figure(data=[edge_trace, node_trace])
    figure.update_layout(
        height=720,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
    )
    return figure


def _limit_graph(nodes: list[GraphNode], edges: list[GraphEdge], max_nodes: int = 90) -> tuple[list[GraphNode], list[GraphEdge], bool]:
    if len(nodes) <= max_nodes:
        return nodes, edges, False

    priority = {"finding": 0, "table": 1, "column": 2, "routine": 3, "fix": 4, "function": 5, "file": 6, "query": 7}
    kept = sorted(nodes, key=lambda node: (priority.get(node.type, 9), -(node.risk_score or 0), node.label))[:max_nodes]
    kept_ids = {node.id for node in kept}
    kept_edges = [edge for edge in edges if edge.source in kept_ids and edge.target in kept_ids]
    return kept, kept_edges, True


def _legend_line() -> str:
    items = [
        ("file", "#38bdf8"),
        ("function", "#22c55e"),
        ("query", "#f59e0b"),
        ("finding", "#ef4444"),
        ("fix", "#a855f7"),
        ("table", "#14b8a6"),
        ("column", "#0ea5e9"),
        ("routine", "#f97316"),
    ]
    parts = [
        f"<span class='ml-legend-item'><span class='ml-legend-swatch' style='background:{color}'></span>{label}</span>"
        for label, color in items
    ]
    return " ".join(parts)


def _impact_lines(items: list[dict[str, Any]]) -> str:
    if not items:
        return "None"
    return ", ".join(f"{item['name']} ({item['count']})" for item in items[:5])


def _connection_strings_masked(result: ScanResult) -> str:
    connection_findings = [finding for finding in result.findings if finding.rule_id == "MYSQL_CONN_001"]
    if not connection_findings:
        return "n/a"
    return "Yes" if all("***:***" in finding.pattern_text for finding in connection_findings) else "No"


def _blast_radius_context(finding: Finding, edges: list[GraphEdge]) -> str:
    prefix = f"finding:{finding.rule_id}:{finding.file_path}:{finding.line_number}:"
    related = [edge for edge in edges if edge.source.startswith(prefix) or edge.target.startswith(prefix)]
    relationships = Counter(edge.relationship for edge in related)
    if not relationships:
        return "No graph context"
    return ", ".join(f"{count} {relationship}" for relationship, count in sorted(relationships.items()))


def _benchmark_report_path_for_selected_demo() -> Path:
    payload = st.session_state.get("scan_payload") or {}
    result: ScanResult | None = payload.get("scan_result")
    demo_name = payload.get("demo_name")
    if result is None or demo_name not in DEMOS:
        return REPORT_PATH / "benchmark_latest.md"
    return Path(DEMOS[demo_name]["out_dir"]) / "benchmark_latest.md"


def _inject_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1440px;}
        .ml-hero {
            padding: 1.6rem 1.8rem;
            border-radius: 24px;
            background:
                radial-gradient(circle at top left, rgba(56, 189, 248, 0.18), transparent 30%),
                linear-gradient(135deg, rgba(15, 23, 42, 0.96), rgba(30, 41, 59, 0.96));
            border: 1px solid rgba(148, 163, 184, 0.22);
            margin-bottom: 1rem;
        }
        .ml-hero h1 {
            margin: 0 0 0.4rem 0;
            font-size: 2.2rem;
            line-height: 1.1;
            color: #f8fafc;
        }
        .ml-hero p {
            margin: 0.15rem 0;
            font-size: 1rem;
            color: #e2e8f0;
        }
        .ml-kicker {
            display: inline-block;
            margin-bottom: 0.65rem;
            padding: 0.3rem 0.6rem;
            border-radius: 999px;
            background: rgba(15, 118, 110, 0.22);
            color: #99f6e4;
            font-size: 0.8rem;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }
        .ml-subtle {color: #cbd5e1;}
        .ml-flow-step {
            min-height: 64px;
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 0.75rem;
            border-radius: 16px;
            background: rgba(15, 23, 42, 0.82);
            border: 1px solid rgba(148, 163, 184, 0.2);
            font-size: 0.92rem;
            font-weight: 600;
            color: #e2e8f0;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
        }
        .ml-flow-arrow {
            min-height: 64px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #94a3b8;
            font-size: 1.3rem;
        }
        .ml-status-pill {
            display: inline-flex;
            justify-content: center;
            align-items: center;
            padding: 0.45rem 0.8rem;
            border-radius: 999px;
            background: rgba(234, 179, 8, 0.14);
            border: 1px solid rgba(234, 179, 8, 0.3);
            color: #fde68a;
            font-size: 0.85rem;
            font-weight: 600;
        }
        .ml-panel {
            padding: 1.3rem;
            border-radius: 20px;
            background: rgba(15, 23, 42, 0.88);
            border: 1px solid rgba(148, 163, 184, 0.22);
            color: #e2e8f0;
        }
        .ml-score {font-size: 3rem; font-weight: 800; line-height: 1; color: #f8fafc;}
        .ml-score-label {margin-top: 0.35rem; font-size: 1rem; color: #e2e8f0; font-weight: 600;}
        .ml-legend-item {display: inline-flex; align-items: center; margin-right: 0.9rem; font-size: 0.85rem;}
        .ml-legend-swatch {
            width: 0.8rem;
            height: 0.8rem;
            border-radius: 999px;
            display: inline-block;
            margin-right: 0.35rem;
            border: 1px solid rgba(255,255,255,0.18);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
