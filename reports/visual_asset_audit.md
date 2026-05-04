# MigrationLens Visual Asset Audit

This audit maps the screenshots in `visuals/` to the release showcase plan and the curated files in `assets/showcase/`.

## Result

The screenshots are valid for the planned local showcase. Most are usable directly; a few are redundant or better kept as optional supporting assets rather than primary README images.

## Classification

| Source screenshot | Curated asset | Status | Why |
|---|---|---|---|
| `Screenshot 2026-05-04 165551.png` | `assets/showcase/dashboard_home.png` | RIGHT_PRIMARY | Best entry screenshot for hero section, process flow, and scan button. |
| `Screenshot 2026-05-04 165654.png` | `assets/showcase/readiness_overview.png` | RIGHT_PRIMARY | Best summary of KPI cards, readiness score, and severity donut. |
| `Screenshot 2026-05-04 165710.png` | `assets/showcase/benchmark_security_schema.png` | RIGHT_PRIMARY | Strong evidence screenshot because it shows benchmark, schema impact, and security together. |
| `Screenshot 2026-05-04 165747.png` | `assets/showcase/findings_table.png` | RIGHT_PRIMARY | Best screenshot for the findings table and schema-aware columns. |
| `Screenshot 2026-05-04 165823.png` | `assets/showcase/finding_detail_validated.png` | RIGHT_PRIMARY | Good validated finding example with clear fix and schema mapping. |
| `Screenshot 2026-05-04 165911.png` | `assets/showcase/finding_detail_additional_examples.png` | RIGHT_OPTIONAL | Useful extra detail examples, but not required if the README already includes one validated and one `NEEDS_REVIEW` example. |
| `Screenshot 2026-05-04 165955.png` | `assets/showcase/finding_detail_needs_review.png` | RIGHT_PRIMARY | Best example for dynamic SQL risk and `NEEDS_REVIEW` validation behavior. |
| `Screenshot 2026-05-04 170027.png` | `assets/showcase/finding_detail_list.png` | REDUNDANT_OPTIONAL | Shows the list view, but it is less informative than the expanded detail screenshots. |
| `Screenshot 2026-05-04 170137.png` | `assets/showcase/blast_radius_graph_raw.png` | RIGHT_OPTIONAL | Useful as a raw graph view, but the dashboard-context graph screenshot explains the feature better. |
| `Screenshot 2026-05-04 170154.png` | `assets/showcase/blast_radius_graph.png` | RIGHT_PRIMARY | Best graph screenshot because it includes the warning, graph, and legend in one frame. |
| `Screenshot 2026-05-04 170215.png` | `assets/showcase/export_panel.png` | RIGHT_PRIMARY | Best export evidence screenshot because it shows the artifact table and real report paths. |

## Recommended README Set

Use these as the primary showcase images in the README:

1. `assets/showcase/dashboard_home.png`
2. `assets/showcase/readiness_overview.png`
3. `assets/showcase/benchmark_security_schema.png`
4. `assets/showcase/findings_table.png`
5. `assets/showcase/finding_detail_validated.png`
6. `assets/showcase/finding_detail_needs_review.png`
7. `assets/showcase/blast_radius_graph.png`
8. `assets/showcase/export_panel.png`

## Assets To Keep But Not Lead With

- `assets/showcase/finding_detail_additional_examples.png`
- `assets/showcase/finding_detail_list.png`
- `assets/showcase/blast_radius_graph_raw.png`

These are valid screenshots, but they are better used in docs or follow-up material than as the main README narrative.
