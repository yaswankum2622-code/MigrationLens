# Deployment

MigrationLens is packaged to run locally and in GitHub Actions. It also includes optional Hugging Face Space deployment material through the checked-in Dockerfile.

## GitHub Setup

1. Push the repository with `.env` excluded from Git.
2. Confirm `.env.example` contains only blank placeholders:

```text
GEMINI_API_KEY=
```

3. Verify GitHub Actions is enabled for the repository.
4. The CI workflow at `.github/workflows/ci.yml` runs:
   - dependency install
   - `python -m pytest`
   - `python -m migrationlens.security.redactor --audit . --release-gate`
   - `python -m migrationlens.rules.fixtures`
   - schema-aware CLI scan
   - benchmark
5. Review uploaded `reports/` artifacts on CI runs.

## Optional Hugging Face Space Setup

Hugging Face deployment is optional. The primary showcase path is the local Streamlit dashboard, captured screenshots/GIFs, generated reports, and benchmark evidence.

If you want to deploy to a Hugging Face Space, use:

- Space SDK: `Docker`
- Entrypoint: the checked-in `Dockerfile`
- Runtime command:

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 7860
```

### Space Secret Name

- `GEMINI_API_KEY`

Keep it unset unless optional Gemini explanation enhancement is desired. The app runs without it.

### Optional Local Environment Variable

- `HF_TOKEN`

Use this only on your local machine when checking Hugging Face build or runtime logs. Do not commit it, do not add it to repository files, and do not echo it into screenshots or pasted terminal transcripts.

### Build and Runtime Log Checks

PowerShell:

```powershell
$env:HF_TOKEN = "<set locally>"
curl -N -H "Authorization: Bearer $env:HF_TOKEN" "https://huggingface.co/api/spaces/<owner>/<space>/logs/build"
curl -N -H "Authorization: Bearer $env:HF_TOKEN" "https://huggingface.co/api/spaces/<owner>/<space>/logs/run"
```

macOS/Linux:

```bash
export HF_TOKEN="<set locally>"
curl -N -H "Authorization: Bearer $HF_TOKEN" "https://huggingface.co/api/spaces/<owner>/<space>/logs/build"
curl -N -H "Authorization: Bearer $HF_TOKEN" "https://huggingface.co/api/spaces/<owner>/<space>/logs/run"
```

Operational rule: keep the token in the shell environment only. Do not hardcode it in scripts, docs, screenshots, or command history snippets that will be published.

## Release Verification

Run before a public release:

```powershell
python -m pytest
python -m migrationlens.security.redactor --audit . --release-gate
python -m migrationlens.cli scan --code-path data/demo_sakila/app --schema-file data/demo_sakila/schema/sakila-schema.sql --out-dir reports --validation-mode sqlglot
python -m migrationlens.benchmark --code-path data/demo_sakila/app --expected data/benchmark/expected_findings.json --out reports/benchmark_latest.md
python -m migrationlens.rules.fixtures
```

Hugging Face live deployment is optional and not required for release readiness. Do not claim it is live unless the Space completes a successful build and the runtime page loads from the current repo state.
