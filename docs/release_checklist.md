# Release Checklist

Use this checklist before marking MigrationLens public on GitHub or announcing a Hugging Face Space.

## Quality Gates

- [ ] `python -m pytest` passes
- [ ] `python -m migrationlens.security.redactor --audit . --release-gate` passes
- [ ] `python -m migrationlens.rules.fixtures` passes
- [ ] `python -m migrationlens.cli scan --code-path data/demo_sakila/app --schema-file data/demo_sakila/schema/sakila-schema.sql --out-dir reports --validation-mode sqlglot` passes
- [ ] `python -m migrationlens.benchmark --code-path data/demo_sakila/app --expected data/benchmark/expected_findings.json --out reports/benchmark_latest.md` passes
- [ ] Benchmark metrics match the published README values

## Security and Packaging

- [ ] `.env` is not tracked
- [ ] `.env.example` contains placeholders only
- [ ] `.gitignore` excludes local secrets, virtualenvs, caches, logs, and temp files
- [ ] No fake live links are published
- [ ] No screenshots or GIFs contain secrets or local machine details

## GitHub Release

- [ ] GitHub Actions is green on the target branch
- [ ] README commands were verified for Windows PowerShell and macOS/Linux shell
- [ ] Sample reports are current
- [ ] Security audit reports are current

## Hugging Face Release

- [ ] Space is configured with SDK `Docker`
- [ ] Dockerfile still runs `streamlit run app.py --server.address 0.0.0.0 --server.port 7860`
- [ ] `GEMINI_API_KEY` secret is configured only if optional Gemini enhancement is desired
- [ ] Build logs show a successful image build
- [ ] Runtime logs show a healthy app start
- [ ] Space UI loads successfully

## Launch Hygiene

- [ ] README updated
- [ ] `docs/deployment.md` updated
- [ ] Screenshots captured
- [ ] No fake claims about live deployment, integrations, or unsupported features
