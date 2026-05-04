# Final GitHub Push

Use these commands after the local release verification is clean.

## Push Commands

```powershell
git status
git add .
git commit -m "Finalize MigrationLens release"
git branch -M main
```

If `origin` is not configured:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/migrationlens.git
```

Push:

```powershell
git push -u origin main
```

## After Push

1. Open the GitHub repository.
2. Open the `Actions` tab.
3. Confirm `CI` is green.
4. Confirm SARIF upload ran or skipped cleanly.
5. Confirm the PR comment workflow is available for pull requests.
6. Confirm README renders correctly.
7. Confirm generated reports are present in the repository where expected.

## Final Showcase Step

Capture screenshots manually from the local Streamlit dashboard:

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

Then add the image assets and commit them separately:

```powershell
git add assets README.md docs/showcase_guide.md docs/screenshot_checklist.md
git commit -m "Add final showcase screenshots"
git push
```
