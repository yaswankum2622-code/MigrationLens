from migrationlens.cli import run_scan


def test_readiness_score_computes():
    result = run_scan("data/demo_sakila/app", "reports")
    assert result.readiness is not None
    assert 0 <= result.readiness.score <= 100
    assert result.readiness.total_findings == len(result.findings)
