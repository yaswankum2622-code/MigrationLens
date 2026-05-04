import pytest

from migrationlens.cli import run_scan
from migrationlens.parsing.code_parser import ParserBackendUnavailable, parse_python_file
from migrationlens.parsing.repo_walker import find_python_files


def test_demo_app_produces_touchpoints():
    files = find_python_files("data/demo_sakila/app")
    touchpoints = []
    for file_path in files:
        touchpoints.extend(parse_python_file(file_path))
    assert files
    assert any("JSON_EXTRACT" in tp.source_text for tp in touchpoints)
    assert any(tp.touchpoint_type == "connection_url" for tp in touchpoints)


def test_ast_backend_still_works():
    touchpoints = parse_python_file("data/demo_sakila/app/routes/customer.py", backend="ast")
    assert touchpoints
    assert all(tp.metadata["parser_backend"] == "ast" for tp in touchpoints)
    assert any("JSON_EXTRACT" in tp.source_text for tp in touchpoints)
    assert all(tp.metadata.get("start_line", 0) >= 1 for tp in touchpoints)
    assert all(tp.metadata.get("end_line", 0) >= tp.metadata.get("start_line", 0) for tp in touchpoints)


def test_auto_backend_works():
    touchpoints = parse_python_file("data/demo_sakila/app/routes/customer.py", backend="auto")
    assert touchpoints
    assert all(tp.metadata.get("parser_backend") in {"ast", "tree_sitter"} for tp in touchpoints)


def test_tree_sitter_backend_skips_if_unavailable():
    try:
        touchpoints = parse_python_file("data/demo_sakila/app/routes/customer.py", backend="tree_sitter")
    except ParserBackendUnavailable as exc:
        pytest.skip(str(exc))
    assert touchpoints
    assert all(tp.metadata["parser_backend"] == "tree_sitter" for tp in touchpoints)
    assert any(tp.metadata.get("cst_extraction_enabled") is True for tp in touchpoints)
    assert all(tp.metadata.get("start_line", 0) >= 1 for tp in touchpoints)


def test_auto_backend_preserves_ast_touchpoint_count_or_falls_back():
    ast_touchpoints = parse_python_file("data/demo_sakila/app/routes/customer.py", backend="ast")
    auto_touchpoints = parse_python_file("data/demo_sakila/app/routes/customer.py", backend="auto")
    auto_backends = {tp.metadata.get("parser_backend") for tp in auto_touchpoints}
    if auto_backends == {"tree_sitter"}:
        assert len(auto_touchpoints) >= len(ast_touchpoints)
    else:
        assert len(auto_touchpoints) == len(ast_touchpoints)
        assert all(tp.metadata.get("parser_fallback_used") is True for tp in auto_touchpoints)


def test_cli_scan_finding_count_remains_stable(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    assert len(result.findings) == 37
    assert result.readiness.score == 15.4
