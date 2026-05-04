import json
import re
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft7Validator

from migrationlens.cli import run_scan
from migrationlens.ui.dashboard import DEMOS


def test_all_streamlit_demo_paths_scan(tmp_path):
    for demo_name, demo in DEMOS.items():
        assert demo["path"].exists(), demo_name
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", demo_name)
        result = run_scan(demo["path"], tmp_path / safe_name, schema_file=demo.get("schema_file"))
        if demo["preview"]:
            assert result.findings
            assert "deterministic" in demo["description"].lower()
        else:
            assert result.findings


def test_oracle_and_mongo_demos_use_deterministic_findings(tmp_path):
    mongo = run_scan("data/demo_mflix_preview", tmp_path / "mongo")
    oracle = run_scan("data/demo_oracle_preview", tmp_path / "oracle")
    assert any(f.rule_id.startswith("MONGO_") for f in mongo.findings)
    assert any(f.rule_id.startswith("ORACLE_") for f in oracle.findings)


def test_sarif_validates_against_schema(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    schema = json.loads(Path("assets/sarif-2.1.0-schema.json").read_text(encoding="utf-8"))
    sarif = json.loads(Path(result.report_paths["sarif"]).read_text(encoding="utf-8"))
    Draft7Validator(schema).validate(sarif)


def test_ci_workflow_contains_benchmark_gating():
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "python -m pytest" in workflow
    assert "python -m migrationlens.cli scan" in workflow
    assert "python -m migrationlens.benchmark" in workflow


def test_secret_audit_script_passes():
    result = subprocess.run(
        [sys.executable, "scripts/secret_audit.py"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = Path("reports/secret_audit_latest.md")
    assert report.exists()
    text = report.read_text(encoding="utf-8")
    assert "` .env`" not in text
    assert "`.env` tracked by git: NO" in text


def test_hf_space_smoke_script_exists():
    script = Path("scripts/hf_space_smoke.ps1")
    assert script.exists()
    text = script.read_text(encoding="utf-8")
    assert "--server.port=$port" in text
    assert "7860" in text
