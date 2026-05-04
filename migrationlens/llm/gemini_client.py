from __future__ import annotations

import json
import os
from typing import Callable, Optional

from pydantic import BaseModel, Field

from migrationlens.models import Finding
from migrationlens.security.redactor import RedactionResult, redact_text


class GeminiExplanation(BaseModel):
    explanation: str = ""
    postgres_fix: str = ""
    confidence_note: str = ""
    warnings: list[str] = Field(default_factory=list)


class GeminiClient:
    def __init__(
        self,
        api_key: str | None = None,
        model_name: str = "gemini-1.5-flash",
        retries: int = 1,
        redactor: Callable[[str], RedactionResult] = redact_text,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
        self.model_name = model_name
        self.retries = max(0, retries)
        self.redactor = redactor
        self.last_redaction_count = 0
        self.last_redaction_types: list[str] = []
        self.last_error: str = ""

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def improve_finding(self, finding: Finding) -> Optional[GeminiExplanation]:
        if not self.enabled:
            self.last_error = "GEMINI_API_KEY is not configured."
            return None

        prompt = self._build_prompt(finding)
        redacted = self.redactor(prompt)
        self.last_redaction_count = int(getattr(redacted, "redaction_count", 0) or 0)
        self.last_redaction_types = list(getattr(redacted, "redaction_types", []) or [])

        for _attempt in range(self.retries + 1):
            try:
                response_text = self._generate(redacted.redacted_text)
                parsed = self._parse_response(response_text)
                if parsed:
                    return parsed
            except Exception as exc:  # noqa: BLE001 - optional LLM path must not break scans.
                self.last_error = str(exc)[:200]
        return None

    def _generate(self, prompt: str) -> str:
        import google.generativeai as genai

        genai.configure(api_key=self.api_key)
        model = genai.GenerativeModel(self.model_name)
        response = model.generate_content(prompt)
        return str(getattr(response, "text", "") or "").strip()

    def _build_prompt(self, finding: Finding) -> str:
        return (
            "You improve explanations for a deterministic PostgreSQL migration-risk linter.\n"
            "Do not detect new findings. Do not change rule_id, severity, risk_level, or confidence.\n"
            "Return compact JSON with keys: explanation, postgres_fix, confidence_note, warnings.\n\n"
            f"rule_id: {finding.rule_id}\n"
            f"severity: {finding.severity}\n"
            f"risk_level: {finding.risk_level}\n"
            f"category: {finding.category}\n"
            f"pattern: {finding.pattern_text}\n"
            f"current_explanation: {finding.explanation}\n"
            f"current_postgres_fix: {finding.suggested_fix}\n"
        )

    def _parse_response(self, response_text: str) -> Optional[GeminiExplanation]:
        if not response_text:
            return None
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()
        try:
            data = json.loads(cleaned)
            if isinstance(data, dict):
                return GeminiExplanation(**data)
        except Exception:
            pass
        return GeminiExplanation(explanation=response_text)
