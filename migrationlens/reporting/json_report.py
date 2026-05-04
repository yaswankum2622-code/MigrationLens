from __future__ import annotations

import json
from pathlib import Path

from migrationlens.models import ScanResult, model_to_dict


def write_json_report(scan_result: ScanResult, out_dir: str | Path) -> Path:
    out_path = Path(out_dir) / "migrationlens_findings.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(model_to_dict(scan_result), indent=2), encoding="utf-8")
    return out_path
