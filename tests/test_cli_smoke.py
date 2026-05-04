from click.testing import CliRunner

from migrationlens.cli import cli


def test_cli_scan_completes(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, ["scan", "--code-path", "data/demo_sakila/app", "--out-dir", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "Files scanned" in result.output
    assert (tmp_path / "migrationlens_findings.json").exists()
