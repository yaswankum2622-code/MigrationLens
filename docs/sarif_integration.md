# SARIF Integration

MigrationLens exports SARIF 2.1.0 at:

```text
reports/migrationlens.sarif
```

GitHub Code Scanning can ingest this file with the `github/codeql-action/upload-sarif` action:

```yaml
- name: Upload MigrationLens SARIF
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: reports/migrationlens.sarif
```

The repository CI currently runs the scan and uploads reports as workflow artifacts. It does not require a GitHub App or Gemini API key.

The checked-in workflow `.github/workflows/ci.yml` now includes:

- `security-events: write`
- schema-aware CLI scan that writes `reports/migrationlens.sarif`
- `github/codeql-action/upload-sarif@v3`
- `continue-on-error: true` for the SARIF upload step so forks or repos without Code Scanning do not break the rest of CI

In addition to SARIF upload, MigrationLens also includes `.github/workflows/pr-comment.yml`, which renders `reports/pr_comment.md` and posts or updates a pull request summary comment using the default `GITHUB_TOKEN`.

This is still workflow-based integration, not a GitHub App or an automated review bot.
