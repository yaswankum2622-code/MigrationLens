from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Iterable

import click
import yaml
from pydantic import BaseModel, Field

from migrationlens.models import ScanResult


IGNORED_DIRS = {".venv", "venv", ".git", "__pycache__", ".pytest_cache", "node_modules", "dist", "build"}
IGNORED_REPORT_DIRS = {"reports"}
IGNORED_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".pyc", ".pyd", ".exe", ".dll"}
IGNORED_FILES = {".env"}
ALLOWLIST_PATH = Path("security_audit_allowlist.yml")


class RedactionResult(BaseModel):
    redacted_text: str
    redaction_count: int = 0
    redaction_types: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SecurityAuditFinding(BaseModel):
    file_path: str
    line_number: int
    redaction_type: str
    classification: str
    masked_preview: str
    recommended_action: str


class SecurityAuditResult(BaseModel):
    scanned_file_count: int
    potential_secret_patterns_found: int
    unredacted_secret_like_strings_remain: bool
    redaction_types: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    findings: list[SecurityAuditFinding] = Field(default_factory=list)
    classification_counts: dict[str, int] = Field(default_factory=dict)
    real_secret_count: int = 0
    needs_review_count: int = 0
    release_gate_passed: bool = False


PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN (?:RSA )?PRIVATE KEY-----.*?-----END (?:RSA )?PRIVATE KEY-----",
    re.DOTALL,
)


SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_key", PRIVATE_KEY_PATTERN),
    ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{16,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b")),
    ("aws_access_key_id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("bearer_token", re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*\b", re.IGNORECASE)),
    (
        "database_url",
        re.compile(
            r"\b(?P<scheme>mysql(?:\+pymysql)?|postgresql|mongodb)://(?P<user>[^:\s/@]+):(?P<password>[^@\s/]+)@",
            re.IGNORECASE,
        ),
    ),
    (
        "env_assignment",
        re.compile(
            r"(?im)^(?P<key>[A-Z0-9_]*(?:PASSWORD|API_KEY|SECRET|TOKEN|GEMINI_API_KEY|HF_TOKEN)[A-Z0-9_]*)=(?P<value>.+)$"
        ),
    ),
    (
        "env_assignment_empty",
        re.compile(
            r"(?im)^(?P<key>[A-Z0-9_]*(?:PASSWORD|API_KEY|SECRET|TOKEN|GEMINI_API_KEY|HF_TOKEN)[A-Z0-9_]*)=\s*$"
        ),
    ),
    (
        "aws_secret_access_key",
        re.compile(r"(?i)(aws_secret_access_key\s*[:=]\s*)([A-Za-z0-9/+=]{32,64})"),
    ),
]


def redact_text(text: str) -> RedactionResult:
    if not text:
        return RedactionResult(redacted_text=text)

    redacted = text
    type_counter: Counter[str] = Counter()

    replacements = [
        ("private_key", PRIVATE_KEY_PATTERN, "[REDACTED_PRIVATE_KEY]"),
        ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{16,}\b"), "[REDACTED_HF_TOKEN]"),
        ("openai_key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_OPENAI_KEY]"),
        ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b"), "[REDACTED_GOOGLE_API_KEY]"),
        ("aws_access_key_id", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_ACCESS_KEY_ID]"),
        (
            "bearer_token",
            re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*\b", re.IGNORECASE),
            "Bearer [REDACTED_TOKEN]",
        ),
        (
            "database_url",
            re.compile(
                r"\b(?P<scheme>mysql(?:\+pymysql)?|postgresql|mongodb)://(?P<user>[^:\s/@]+):(?P<password>[^@\s/]+)@",
                re.IGNORECASE,
            ),
            lambda m: f"{m.group('scheme')}://***:***@",
        ),
        (
            "env_assignment",
            re.compile(
                r"(?im)^(?P<key>[A-Z0-9_]*(?:PASSWORD|API_KEY|SECRET|TOKEN|GEMINI_API_KEY|HF_TOKEN)[A-Z0-9_]*)=(?P<value>.+)$"
            ),
            lambda m: f"{m.group('key')}=[REDACTED]",
        ),
        (
            "aws_secret_access_key",
            re.compile(r"(?i)(aws_secret_access_key\s*[:=]\s*)([A-Za-z0-9/+=]{32,64})"),
            lambda m: f"{m.group(1)}[REDACTED]",
        ),
    ]

    for redaction_type, pattern, replacement in replacements:
        redacted, count = _sub(pattern, replacement, redacted)
        if count:
            type_counter[redaction_type] += count

    entropy_matches = list(_find_entropy_tokens(redacted))
    for token in entropy_matches:
        redacted, count = re.subn(re.escape(token), "[REDACTED_SECRET]", redacted)
        if count:
            type_counter["high_entropy_token"] += count

    return RedactionResult(
        redacted_text=redacted,
        redaction_count=sum(type_counter.values()),
        redaction_types=sorted(type_counter),
    )


def apply_redaction_to_scan_result(scan_result: ScanResult) -> ScanResult:
    type_counter: Counter[str] = Counter()
    total_count = 0

    for touchpoint in scan_result.touchpoints:
        source = redact_text(touchpoint.source_text)
        context = redact_text(touchpoint.context)
        touchpoint.source_text = source.redacted_text
        touchpoint.context = context.redacted_text
        total_count += source.redaction_count + context.redaction_count
        type_counter.update(source.redaction_types)
        type_counter.update(context.redaction_types)

    for finding in scan_result.findings:
        pattern = redact_text(finding.pattern_text)
        explanation = redact_text(finding.explanation)
        fix = redact_text(finding.suggested_fix)
        message = redact_text(finding.message)
        finding.pattern_text = pattern.redacted_text
        finding.explanation = explanation.redacted_text
        finding.suggested_fix = fix.redacted_text
        finding.message = message.redacted_text
        total_count += pattern.redaction_count + explanation.redaction_count + fix.redaction_count + message.redaction_count
        type_counter.update(pattern.redaction_types)
        type_counter.update(explanation.redaction_types)
        type_counter.update(fix.redaction_types)
        type_counter.update(message.redaction_types)

    validation_summary = scan_result.validation_summary
    if validation_summary:
        for key in ("postgres_dsn_masked",):
            value = str(validation_summary.get(key, ""))
            result = redact_text(value)
            validation_summary[key] = result.redacted_text
            total_count += result.redaction_count
            type_counter.update(result.redaction_types)
        warnings = []
        for warning in validation_summary.get("sandbox_warnings", []):
            result = redact_text(str(warning))
            warnings.append(result.redacted_text)
            total_count += result.redaction_count
            type_counter.update(result.redaction_types)
        validation_summary["sandbox_warnings"] = warnings

    scan_result.security_summary = {
        "security_redaction_enabled": True,
        "redaction_count": total_count,
        "redaction_types": sorted(type_counter),
    }
    return scan_result


def audit_path(path: str | Path, release_gate: bool = False) -> SecurityAuditResult:
    root = Path(path)
    scanned_file_count = 0
    findings: list[SecurityAuditFinding] = []
    redaction_types: Counter[str] = Counter()
    warnings: list[str] = []

    for file_path in _iter_text_files(root, include_reports=False):
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        scanned_file_count += 1
        relative_path = str(file_path.relative_to(root if root.is_dir() else file_path.parent))
        findings.extend(_scan_content(relative_path, content))

    classification_counts = Counter(finding.classification for finding in findings)
    redaction_types.update(finding.redaction_type for finding in findings)
    real_secret_count = classification_counts.get("REAL_SECRET", 0)
    needs_review_count = classification_counts.get("NEEDS_REVIEW", 0)
    release_gate_passed = real_secret_count == 0 and needs_review_count == 0
    unredacted_remain = real_secret_count > 0 or needs_review_count > 0

    allowlist = _load_allowlist()
    disallowed = sorted(
        classification
        for classification, count in classification_counts.items()
        if count and classification not in allowlist
    )
    if disallowed:
        warnings.append(f"Disallowed classifications present: {', '.join(disallowed)}")

    result = SecurityAuditResult(
        scanned_file_count=scanned_file_count,
        potential_secret_patterns_found=len(findings),
        unredacted_secret_like_strings_remain=unredacted_remain,
        redaction_types=sorted(redaction_types),
        warnings=warnings,
        findings=findings,
        classification_counts=dict(sorted(classification_counts.items())),
        real_secret_count=real_secret_count,
        needs_review_count=needs_review_count,
        release_gate_passed=release_gate_passed,
    )
    write_security_redaction_audit(result)
    write_security_redaction_findings(result)
    if release_gate and not release_gate_passed:
        raise click.ClickException("Security release gate failed.")
    return result


def write_security_redaction_audit(
    audit_result: SecurityAuditResult,
    out_dir: str | Path = "reports",
) -> Path:
    out_path = Path(out_dir) / "security_redaction_audit.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Security Redaction Audit",
        "",
        f"- Scanned file count: {audit_result.scanned_file_count}",
        f"- Potential secret patterns found: {audit_result.potential_secret_patterns_found}",
        f"- Unredacted secret-like strings remain: {audit_result.unredacted_secret_like_strings_remain}",
        f"- REAL_SECRET count: {audit_result.real_secret_count}",
        f"- NEEDS_REVIEW count: {audit_result.needs_review_count}",
        f"- Release gate passed: {audit_result.release_gate_passed}",
        f"- Redaction types: {', '.join(audit_result.redaction_types) if audit_result.redaction_types else 'None'}",
        "",
        "## Classification Counts",
        "",
    ]
    if audit_result.classification_counts:
        lines.extend(
            f"- {classification}: {count}"
            for classification, count in audit_result.classification_counts.items()
        )
    else:
        lines.append("- None.")
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Environment variable names alone are allowed.",
            "- This audit reports pattern matches only and never prints secret values.",
            "",
            "## Warnings",
            "",
        ]
    )
    if audit_result.warnings:
        lines.extend(f"- {warning}" for warning in audit_result.warnings)
    else:
        lines.append("- None.")
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def write_security_redaction_findings(
    audit_result: SecurityAuditResult,
    out_dir: str | Path = "reports",
) -> Path:
    out_path = Path(out_dir) / "security_redaction_findings.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "summary": {
            "scanned_file_count": audit_result.scanned_file_count,
            "potential_secret_patterns_found": audit_result.potential_secret_patterns_found,
            "classification_counts": audit_result.classification_counts,
            "real_secret_count": audit_result.real_secret_count,
            "needs_review_count": audit_result.needs_review_count,
            "release_gate_passed": audit_result.release_gate_passed,
        },
        "findings": [finding.model_dump(mode="json") for finding in audit_result.findings],
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


@click.command()
@click.option("--audit", "audit_target", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--release-gate", is_flag=True, default=False)
def main(audit_target: Path, release_gate: bool) -> None:
    result = audit_path(audit_target, release_gate=release_gate)
    click.echo(f"Scanned files: {result.scanned_file_count}")
    click.echo(f"Potential secret patterns found: {result.potential_secret_patterns_found}")
    click.echo(f"REAL_SECRET count: {result.real_secret_count}")
    click.echo(f"NEEDS_REVIEW count: {result.needs_review_count}")
    click.echo(f"Release gate passed: {result.release_gate_passed}")
    click.echo(f"Report: reports{os.sep}security_redaction_audit.md")


def _scan_content(file_path: str, content: str) -> list[SecurityAuditFinding]:
    findings: list[SecurityAuditFinding] = []
    for redaction_type, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(content):
            line_number = content.count("\n", 0, match.start()) + 1
            matched_text = match.group(0)
            findings.append(
                SecurityAuditFinding(
                    file_path=file_path.replace("\\", "/"),
                    line_number=line_number,
                    redaction_type=redaction_type,
                    classification=_classify(file_path, redaction_type, matched_text),
                    masked_preview=_masked_preview(redaction_type, matched_text),
                    recommended_action=_recommended_action(file_path, redaction_type, matched_text),
                )
            )
    for token in _find_entropy_tokens(content):
        line_number = content.count("\n", 0, content.find(token)) + 1
        findings.append(
            SecurityAuditFinding(
                file_path=file_path.replace("\\", "/"),
                line_number=line_number,
                redaction_type="high_entropy_token",
                classification=_classify(file_path, "high_entropy_token", token),
                masked_preview="[REDACTED_SECRET]",
                recommended_action=_recommended_action(file_path, "high_entropy_token", token),
            )
        )
    return findings


def _classify(file_path: str, redaction_type: str, matched_text: str) -> str:
    normalized_path = file_path.replace("\\", "/").lower()
    text = matched_text.strip()
    if redaction_type == "env_assignment" and text.endswith("="):
        return "ENV_VAR_NAME_ONLY"
    if redaction_type == "env_assignment_empty":
        return "ENV_VAR_NAME_ONLY"
    if "***" in text or "[REDACTED" in text:
        return "GENERATED_MASKED_OUTPUT"
    if any(part in normalized_path for part in ("tests/",)):
        return "TEST_FIXTURE"
    if any(part in normalized_path for part in ("docs/", "migrationlens_charter_v3.md", "readme.md")):
        return "DOC_EXAMPLE"
    if normalized_path.endswith(".env.example"):
        return "ENV_VAR_NAME_ONLY"
    if redaction_type == "database_url" and any(token in text for token in ("demo_", "user:password@", "user:pass@", "user:***@", "host/db", "localhost")):
        return "SAFE_PLACEHOLDER"
    if redaction_type == "env_assignment":
        key, _, value = text.partition("=")
        if not value:
            return "ENV_VAR_NAME_ONLY"
        if _looks_like_placeholder(value):
            return "SAFE_PLACEHOLDER"
        return "REAL_SECRET"
    if redaction_type in {"google_api_key", "huggingface_token", "openai_key", "aws_access_key_id", "aws_secret_access_key", "bearer_token", "private_key"}:
        return "REAL_SECRET"
    if redaction_type == "high_entropy_token":
        lowered = text.lower()
        if "expected_findings" in lowered or "benchmark_latest" in lowered:
            return "DOC_EXAMPLE"
        if any(
            part in normalized_path
            for part in (
                "migrationlens/security/redactor.py",
                "scripts/secret_audit.py",
                ".github/workflows/",
                "migrationlens/rules/catalog/",
            )
        ):
            return "DOC_EXAMPLE"
        return "NEEDS_REVIEW"
    return "NEEDS_REVIEW"


def _recommended_action(file_path: str, redaction_type: str, matched_text: str) -> str:
    classification = _classify(file_path, redaction_type, matched_text)
    if classification == "REAL_SECRET":
        return "Replace with a safe placeholder and rotate the original secret outside the repository."
    if classification == "NEEDS_REVIEW":
        return "Convert to a clearly fake fixture or document why it is safe."
    if classification == "ENV_VAR_NAME_ONLY":
        return "No change required."
    if classification == "GENERATED_MASKED_OUTPUT":
        return "No change required; masked output is safe."
    if classification == "TEST_FIXTURE":
        return "Keep as a clearly fake test fixture."
    if classification == "DOC_EXAMPLE":
        return "Keep as a documentation example with safe placeholder content."
    if classification == "SAFE_PLACEHOLDER":
        return "Keep as a safe placeholder."
    return "Review manually."


def _masked_preview(redaction_type: str, matched_text: str) -> str:
    result = redact_text(matched_text)
    if result.redacted_text != matched_text:
        return result.redacted_text[:120]
    if redaction_type == "env_assignment":
        key = matched_text.split("=", 1)[0]
        return f"{key}=[REDACTED]"
    if redaction_type == "env_assignment_empty":
        key = matched_text.split("=", 1)[0]
        return f"{key}=[REDACTED]"
    return "[REDACTED_SECRET]"


def _load_allowlist() -> set[str]:
    if not ALLOWLIST_PATH.exists():
        return set()
    data = yaml.safe_load(ALLOWLIST_PATH.read_text(encoding="utf-8")) or {}
    values = data.get("allowed_classifications", [])
    return {str(value) for value in values}


def _iter_text_files(root: Path, include_reports: bool) -> Iterable[Path]:
    excluded_dirs = set(IGNORED_DIRS)
    if not include_reports:
        excluded_dirs |= IGNORED_REPORT_DIRS
    if root.is_file():
        if _is_text_candidate(root):
            yield root
        return
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in excluded_dirs for part in path.parts):
            continue
        if path.name in IGNORED_FILES:
            continue
        if not _is_text_candidate(path):
            continue
        yield path


def _is_text_candidate(path: Path) -> bool:
    if path.suffix.lower() in IGNORED_SUFFIXES:
        return False
    try:
        with path.open("rb") as handle:
            chunk = handle.read(1024)
    except OSError:
        return False
    if b"\x00" in chunk:
        return False
    return True


def _sub(pattern, replacement, text: str) -> tuple[str, int]:
    if callable(replacement):
        return pattern.subn(replacement, text)
    return pattern.subn(replacement, text)


def _find_entropy_tokens(text: str) -> Iterable[str]:
    for token in re.findall(r"\b[A-Za-z0-9_\-\/+=]{32,}\b", text):
        if token.startswith("[REDACTED") or token.startswith("AIza") or token.startswith("AKIA"):
            continue
        if token.isdigit() or token.isalpha():
            continue
        if _shannon_entropy(token) >= 4.0:
            yield token


def _shannon_entropy(value: str) -> float:
    counts = Counter(value)
    length = len(value)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())


def _looks_like_placeholder(value: str) -> bool:
    normalized = value.strip().strip("'\"").lower()
    return normalized in {
        "",
        "example",
        "placeholder",
        "changeme",
        "replace_me",
        "replace-this",
        "demo",
        "demo_user",
        "demo_password",
        "***",
    } or "example" in normalized or "demo" in normalized or "placeholder" in normalized


if __name__ == "__main__":
    main()
