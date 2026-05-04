from pathlib import Path


def test_ci_uploads_sarif_to_code_scanning():
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "github/codeql-action/upload-sarif@v3" in workflow
    assert "sarif_file: reports/migrationlens.sarif" in workflow


def test_ci_has_security_events_permission():
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "security-events: write" in workflow
    assert "contents: read" in workflow
