def test_imports():
    import migrationlens
    from migrationlens.cli import run_scan

    assert migrationlens.__version__
    assert callable(run_scan)
