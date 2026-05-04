import json
import sys
import types
from pathlib import Path

from click.testing import CliRunner

from migrationlens.cli import run_scan
from migrationlens.llm.explainer import explain_finding
from migrationlens.models import Finding
from migrationlens.security.redactor import audit_path, main as redactor_main, redact_text


def test_redacts_hf_token():
    token = "hf_" + "abcdefghijklmnopqrstuvwxyz123456"
    result = redact_text(f"token={token}")
    assert "hf_" not in result.redacted_text
    assert "huggingface_token" in result.redaction_types


def test_redacts_sk_key():
    key = "sk-" + "abcdefghijklmnopqrstuvwxyz123456"
    result = redact_text(key)
    assert "sk-" not in result.redacted_text
    assert "openai_key" in result.redaction_types


def test_redacts_database_url_password():
    result = redact_text("mysql+pymysql://user:password@localhost:3306/db")
    assert "***:***@" in result.redacted_text
    assert "password@" not in result.redacted_text


def test_redacts_bearer_token():
    result = redact_text("Authorization: Bearer abcdefghijklmnopqrstuvwxyz123456")
    assert "Bearer [REDACTED_TOKEN]" in result.redacted_text


def test_redacts_env_style_gemini_api_key():
    key = "AIza" + "SyExampleExampleExample123456"
    result = redact_text(f"GEMINI_API_KEY={key}")
    assert "GEMINI_API_KEY=[REDACTED]" in result.redacted_text


def test_redacts_private_key_block():
    text = "-----BEGIN PRIVATE KEY-----\nabc123\n-----END PRIVATE KEY-----"
    result = redact_text(text)
    assert "[REDACTED_PRIVATE_KEY]" in result.redacted_text


def test_does_not_redact_harmless_words():
    result = redact_text("customer profile city migration")
    assert result.redaction_count == 0
    assert result.redacted_text == "customer profile city migration"


def test_explainer_calls_redactor_before_gemini_payload(monkeypatch):
    calls = []

    def fake_redact_text(text: str):
        calls.append(text)
        return types.SimpleNamespace(redacted_text="[REDACTED_PROMPT]")

    class FakeResponse:
        text = "Improved explanation."

    class FakeModel:
        def __init__(self, *_args, **_kwargs):
            pass

        def generate_content(self, prompt):
            assert prompt == "[REDACTED_PROMPT]"
            return FakeResponse()

    fake_genai = types.SimpleNamespace(
        configure=lambda **_kwargs: None,
        GenerativeModel=FakeModel,
    )

    monkeypatch.setenv("GEMINI_API_KEY", "AIza" + "ExampleExampleExample123456")
    monkeypatch.setattr("migrationlens.llm.explainer.redact_text", fake_redact_text)
    fake_google = types.ModuleType("google")
    fake_google.generativeai = fake_genai
    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_genai)

    finding = Finding(
        rule_id="MYSQL_JSON_001",
        file_path="app.py",
        line_number=1,
        category="test",
        severity="high",
        risk_level="WILL_BREAK",
        risk_score=80,
        confidence=1.0,
        pattern_text="mysql+pymysql://user:pass@localhost/db",
        message="test",
        explanation="Explain this",
        suggested_fix="SELECT 1",
    )
    explain_finding(finding)
    assert calls
    assert finding.explanation == "Improved explanation."


def test_reports_do_not_expose_mysql_password(tmp_path):
    result = run_scan(
        "data/demo_sakila/app",
        tmp_path,
        schema_file="data/demo_sakila/schema/sakila-schema.sql",
        validation_mode="sqlglot",
    )
    json_text = Path(result.report_paths["json"]).read_text(encoding="utf-8")
    markdown_text = Path(result.report_paths["markdown"]).read_text(encoding="utf-8")
    sarif_text = Path(result.report_paths["sarif"]).read_text(encoding="utf-8")
    assert "sakila:sakila" not in json_text
    assert "sakila:sakila" not in markdown_text
    assert "sakila:sakila" not in sarif_text
    assert "***:***@" in json_text


def test_audit_command_runs(tmp_path):
    target = tmp_path / "sample.py"
    token = "hf_" + "abcdefghijklmnopqrstuvwxyz123456"
    target.write_text(f"HF_TOKEN={token}", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(redactor_main, ["--audit", str(tmp_path)])
    assert result.exit_code == 0, result.output
    report = Path("reports/security_redaction_audit.md")
    assert report.exists()
    text = report.read_text(encoding="utf-8")
    assert "Potential secret patterns found" in text


def test_audit_classifies_fake_test_tokens_as_test_fixture(tmp_path):
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    token = "hf_" + "abcdefghijklmnopqrstuvwxyz123456"
    (test_dir / "test_fake.py").write_text(f"VALUE = '{token}'", encoding="utf-8")
    result = audit_path(tmp_path)
    assert result.findings[0].classification == "TEST_FIXTURE"


def test_audit_classifies_env_example_variable_name_only(tmp_path):
    env_file = tmp_path / ".env.example"
    env_file.write_text("GEMINI_API_KEY=\n", encoding="utf-8")
    result = audit_path(tmp_path)
    assert result.findings[0].classification == "ENV_VAR_NAME_ONLY"


def test_audit_classifies_masked_db_url_as_generated_masked_output(tmp_path):
    doc = tmp_path / "README.md"
    doc.write_text("mysql+pymysql://***:***@localhost:3306/sakila", encoding="utf-8")
    result = audit_path(tmp_path)
    assert result.findings[0].classification == "GENERATED_MASKED_OUTPUT"


def test_audit_classifies_expected_findings_path_as_doc_example(tmp_path):
    src = tmp_path / "dashboard.py"
    src.write_text("EXPECTED = 'data/benchmark/expected_findings.json'\n", encoding="utf-8")
    result = audit_path(tmp_path)
    assert result.findings[0].classification == "DOC_EXAMPLE"


def test_audit_fails_if_real_hf_token_appears_outside_tests_docs(tmp_path):
    src = tmp_path / "app.py"
    token = "hf_" + "abcdefghijklmnopqrstuvwxyz123456"
    src.write_text(f"VALUE = '{token}'", encoding="utf-8")
    result = audit_path(tmp_path)
    assert result.real_secret_count > 0
    assert result.release_gate_passed is False


def test_audit_fails_if_api_key_assignment_has_non_placeholder_value(tmp_path):
    env_file = tmp_path / "config.env"
    key = "AIza" + "SyExampleExampleExample123456"
    env_file.write_text(f"GEMINI_API_KEY={key}", encoding="utf-8")
    result = audit_path(tmp_path)
    assert result.real_secret_count > 0


def test_audit_json_never_stores_raw_secret_values(tmp_path):
    target = tmp_path / "sample.py"
    token = "hf_" + "abcdefghijklmnopqrstuvwxyz123456"
    target.write_text(f"VALUE = '{token}'", encoding="utf-8")
    audit_path(tmp_path)
    payload = json.loads(Path("reports/security_redaction_findings.json").read_text(encoding="utf-8"))
    dumped = json.dumps(payload)
    assert token not in dumped


def test_release_gate_command_passes_for_allowed_categories(tmp_path):
    (tmp_path / ".env.example").write_text("GEMINI_API_KEY=\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(redactor_main, ["--audit", str(tmp_path), "--release-gate"])
    assert result.exit_code == 0, result.output
