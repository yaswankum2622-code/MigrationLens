# Security Redaction Audit

- Scanned file count: 175
- Potential secret patterns found: 73
- Unredacted secret-like strings remain: False
- REAL_SECRET count: 0
- NEEDS_REVIEW count: 0
- Release gate passed: True
- Redaction types: bearer_token, database_url, env_assignment_empty, high_entropy_token, private_key

## Classification Counts

- DOC_EXAMPLE: 31
- ENV_VAR_NAME_ONLY: 2
- GENERATED_MASKED_OUTPUT: 6
- SAFE_PLACEHOLDER: 2
- TEST_FIXTURE: 32

## Notes

- Environment variable names alone are allowed.
- This audit reports pattern matches only and never prints secret values.

## Warnings

- None.