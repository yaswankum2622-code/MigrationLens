from __future__ import annotations

import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "secret_audit_latest.md"
SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z_-]{20,}"),
    re.compile(r"(?i)(api[_-]?key|secret|token)\s*=\s*['\"]?[0-9A-Za-z_-]{16,}"),
]
EXCLUDED_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "reports"}
EXCLUDED_FILES = {".env"}


def main() -> int:
    tracked_env = _git(["ls-files", "--", ".env"]).strip()
    env_history = _git(["log", "--oneline", "--", ".env"]).strip()
    findings = []
    for path in _iter_project_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                findings.append(str(path.relative_to(ROOT)))
                break

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Secret Audit",
        "",
        f"- `.env` tracked by git: {'YES' if tracked_env else 'NO'}",
        f"- `.env` has git history: {'YES' if env_history else 'NO'}",
        f"- Secret-like patterns in project files excluding `.env`: {len(findings)}",
        "",
    ]
    if findings:
        lines.append("## Files Requiring Review")
        lines.extend(f"- `{item}`" for item in findings)
    else:
        lines.append("No secret-like patterns were found in scanned project files.")
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(REPORT)
    return 1 if tracked_env or env_history or findings else 0


def _iter_project_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if path.name in EXCLUDED_FILES:
            continue
        yield path


def _git(args: list[str]) -> str:
    try:
        result = subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True, check=False)
        return result.stdout
    except FileNotFoundError:
        return ""


if __name__ == "__main__":
    raise SystemExit(main())
