import json
import sys
import types

from migrationlens.llm.explainer import explain_finding
from migrationlens.llm.gemini_client import GeminiClient
from migrationlens.models import Finding


def test_gemini_client_disabled_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = GeminiClient()
    assert client.enabled is False
    assert client.improve_finding(_finding()) is None


def test_gemini_failure_falls_back(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")

    class FailingModel:
        def generate_content(self, _prompt):
            raise RuntimeError("network unavailable")

    fake_genai = types.SimpleNamespace(configure=lambda **_kwargs: None, GenerativeModel=lambda *_args: FailingModel())
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_genai)

    finding = _finding()
    result = explain_finding(finding)
    assert result.explanation == "default explanation"
    assert result.metadata["llm_fallback_used"] is True


def test_gemini_structured_response_parsed(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    payload = {
        "explanation": "Improved deterministic explanation.",
        "postgres_fix": "SELECT profile ->> 'city' FROM customer",
        "confidence_note": "Uses the existing rule context only.",
        "warnings": ["review table aliases"],
    }

    class Response:
        text = json.dumps(payload)

    class FakeModel:
        def generate_content(self, _prompt):
            return Response()

    fake_genai = types.SimpleNamespace(configure=lambda **_kwargs: None, GenerativeModel=lambda *_args: FakeModel())
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_genai)

    result = explain_finding(_finding())
    assert result.explanation == payload["explanation"]
    assert result.suggested_fix == payload["postgres_fix"]
    assert result.rule_id == "MYSQL_JSON_001"
    assert result.severity == "critical"
    assert result.metadata["llm_fallback_used"] is False


def test_gemini_payload_is_redacted_before_request(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    prompts = []

    class Response:
        text = "Improved."

    class FakeModel:
        def generate_content(self, prompt):
            prompts.append(prompt)
            return Response()

    fake_genai = types.SimpleNamespace(configure=lambda **_kwargs: None, GenerativeModel=lambda *_args: FakeModel())
    monkeypatch.setitem(sys.modules, "google.generativeai", fake_genai)

    finding = _finding(pattern_text="mysql+pymysql://user:password@localhost/db")
    explain_finding(finding)
    assert prompts
    assert "password@" not in prompts[0]
    assert "***:***@" in prompts[0]


def _finding(pattern_text: str = "JSON_EXTRACT(customer.profile, '$.city')") -> Finding:
    return Finding(
        rule_id="MYSQL_JSON_001",
        file_path="app.py",
        line_number=1,
        category="JSON",
        severity="critical",
        risk_level="WILL_BREAK",
        risk_score=90,
        confidence=1.0,
        pattern_text=pattern_text,
        message="message",
        explanation="default explanation",
        suggested_fix="customer.profile ->> 'city'",
    )
