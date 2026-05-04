import json
import subprocess
import sys
from pathlib import Path

from migrationlens.cli import run_scan
from scripts.render_pr_comment import render_pr_comment


def test_pr_comment_workflow_exists_and_has_permissions():
    workflow = Path(".github/workflows/pr-comment.yml").read_text(encoding="utf-8")
    assert "pull_request:" in workflow
    assert "pull-requests: write" in workflow
    assert "render_pr_comment.py" in workflow


def test_render_pr_comment_contains_findings_and_readiness(tmp_path):
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        validation_mode="sqlglot",
    )
    payload = json.loads(Path(result.report_paths["json"]).read_text(encoding="utf-8"))
    benchmark_md = (
        "# MigrationLens Benchmark\n\n"
        "- Recall: 100.0%\n"
        "- Approximate false-positive percentage: 0.0%\n"
        "- Result: PASS\n"
    )
    comment = render_pr_comment(payload, benchmark_md)
    assert "Findings: 37" in comment
    assert "Readiness score: 15.4" in comment
    assert "Benchmark recall: 100.0%" in comment


def test_render_pr_comment_does_not_expose_raw_credentials(tmp_path):
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        validation_mode="sqlglot",
    )
    payload = json.loads(Path(result.report_paths["json"]).read_text(encoding="utf-8"))
    comment = render_pr_comment(payload, "")
    assert "sakila:sakila" not in comment
    assert "***:***" not in comment or "mysql+pymysql://***:***@" in comment


def test_render_pr_comment_script_writes_output(tmp_path):
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path / "scan",
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        validation_mode="sqlglot",
    )
    out_path = tmp_path / "pr_comment.md"
    command = [
        sys.executable,
        "scripts/render_pr_comment.py",
        "--scan-json",
        result.report_paths["json"],
        "--benchmark-md",
        "reports/benchmark_latest.md",
        "--out",
        str(out_path),
    ]
    completed = subprocess.run(command, text=True, capture_output=True, check=False)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    text = out_path.read_text(encoding="utf-8")
    assert "MigrationLens PR Summary" in text
    assert "Findings: 37" in text
