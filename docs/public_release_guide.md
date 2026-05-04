# Public Release Guide

Use this guide to move MigrationLens from local release-ready state to a public GitHub repository. Hugging Face deployment is optional and is not required for release readiness.

## Step 1 - Commit Release Prep

```powershell
git add .
git commit -m "Prepare public release workflow"
git status
```

Expected result:

- the working tree is clean after commit
- no local `.env` or other secret files are staged

## Step 2 - Push To GitHub

For a new remote:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/migrationlens.git
git branch -M main
git push -u origin main
```

If the remote already exists:

```powershell
git remote -v
git push -u origin main
```

Repository-specific note:

```powershell
git remote add origin https://github.com/yaswankum2622-code/MigrationLens.git
git branch -M main
git push -u origin main
```

If `origin` already exists, do not add it again. Verify with `git remote -v` and push the current branch.

## Step 3 - Verify GitHub Actions

After pushing:

1. Open the GitHub repository.
2. Go to the `Actions` tab.
3. Confirm the CI workflow is green.

The CI workflow must run:

- dependency install
- `python -m pytest`
- `python -m migrationlens.security.redactor --audit . --release-gate`
- `python -m migrationlens.rules.fixtures`
- schema-aware CLI scan
- benchmark
- SARIF upload for GitHub Code Scanning

If pull requests are part of your workflow, also confirm the PR comment workflow is enabled:

- `.github/workflows/pr-comment.yml`
- `scripts/render_pr_comment.py`
- comment output `reports/pr_comment.md`

If CI is red, fix that before calling the repository public-release-ready.

## Step 4 - Optional Hugging Face Space Rebuild

This step is optional. The project can be released and showcased through:

- local Streamlit dashboard
- screenshots/GIFs
- GitHub repository
- generated reports
- benchmark evidence
- SARIF export

If you want a Hugging Face Space as an extra deployment target, use:

- Space SDK: `Docker`
- Dockerfile command:

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 7860
```

Secrets:

- required only if optional Gemini enhancement is desired: `GEMINI_API_KEY`
- do not add `HF_TOKEN` as a Space secret unless the app itself needs Hugging Face API access
- `HF_TOKEN` is for local log checks only

## Step 5 - Optional Live Hugging Face Verification

After the Space rebuilds, verify:

- the app loads
- the demo scan button works
- findings show `37`
- readiness score shows `15.4`
- reports and graph sections render
- no secret-related or API-related error appears

Do not claim the Space is live until these checks pass from the current repository state. This is optional deployment proof, not a release blocker.
