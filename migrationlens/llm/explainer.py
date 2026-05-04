from migrationlens.models import Finding
from migrationlens.security.redactor import redact_text
from migrationlens.llm.gemini_client import GeminiClient


def explain_finding(finding: Finding) -> Finding:
    default_explanation = finding.explanation
    default_fix = finding.suggested_fix
    client = GeminiClient(redactor=redact_text)
    finding.metadata["llm_enabled"] = client.enabled
    finding.metadata["llm_model"] = client.model_name if client.enabled else None
    finding.metadata["llm_fallback_used"] = True
    if not client.enabled:
        return finding

    improved = client.improve_finding(finding)
    finding.metadata["llm_redaction_count"] = client.last_redaction_count
    finding.metadata["llm_redaction_types"] = client.last_redaction_types
    if improved is None:
        finding.explanation = default_explanation
        finding.suggested_fix = default_fix
        finding.metadata["llm_error"] = client.last_error
        return finding

    if improved.explanation:
        finding.explanation = improved.explanation
    if improved.postgres_fix:
        finding.suggested_fix = improved.postgres_fix
    finding.metadata["llm_fallback_used"] = False
    finding.metadata["llm_confidence_note"] = improved.confidence_note
    finding.metadata["llm_warnings"] = improved.warnings
    return finding


def explain_many(findings: list[Finding]) -> list[Finding]:
    return [explain_finding(finding) for finding in findings]
