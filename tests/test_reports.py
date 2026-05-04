import json
from pathlib import Path

from migrationlens.cli import run_scan


def test_reports_are_valid(tmp_path):
    result = run_scan("data/demo_sakila/app", tmp_path)
    json_path = Path(result.report_paths["json"])
    sarif_path = Path(result.report_paths["sarif"])
    assert json_path.exists()
    assert sarif_path.exists()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    sarif = json.loads(sarif_path.read_text(encoding="utf-8"))
    assert payload["findings"]
    assert sarif["version"] == "2.1.0"
