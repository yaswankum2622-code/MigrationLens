from migrationlens.benchmark import evaluate_benchmark
from migrationlens.cli import run_scan
from migrationlens.parsing.repo_walker import find_code_files
from migrationlens.rules.engine import RuleEngine


def test_multidialect_rules_load_with_source_dialect():
    rules = RuleEngine().rules
    rule_ids = {rule.rule_id for rule in rules}
    assert len(rules) >= 55
    assert "ORACLE_CONNECT_BY_001" in rule_ids
    assert "MONGO_LOOKUP_001" in rule_ids
    assert "JAVA_JDBC_URL_001" in rule_ids
    assert "NODE_PRISMA_QUERY_RAW_001" in rule_ids
    assert "CSHARP_FROM_SQL_RAW_001" in rule_ids
    assert all(rule.source_dialect for rule in rules if rule.rule_id.startswith(("ORACLE_", "MONGO_", "JAVA_", "NODE_", "CSHARP_")))


def test_code_walker_detects_non_python_files():
    files = find_code_files("data/demo_java_app")
    assert any(path.suffix == ".java" for path in files)


def test_oracle_demo_produces_deterministic_findings(tmp_path):
    result = run_scan("data/demo_oracle_preview", tmp_path)
    rule_ids = {finding.rule_id for finding in result.findings}
    assert "ORACLE_CONNECT_BY_001" in rule_ids
    assert "ORACLE_ROWNUM_001" in rule_ids
    assert all(finding.metadata.get("source_dialect") == "oracle" for finding in result.findings)


def test_mongo_demo_produces_deterministic_findings(tmp_path):
    result = run_scan("data/demo_mflix_preview", tmp_path)
    rule_ids = {finding.rule_id for finding in result.findings}
    assert "MONGO_LOOKUP_001" in rule_ids
    assert "MONGO_REGEX_001" in rule_ids
    assert all(finding.metadata.get("source_dialect") == "mongodb" for finding in result.findings)


def test_java_node_csharp_demos_produce_findings(tmp_path):
    java = run_scan("data/demo_java_app", tmp_path / "java")
    node = run_scan("data/demo_node_app", tmp_path / "node")
    csharp = run_scan("data/demo_csharp_app", tmp_path / "csharp")
    assert any(f.rule_id == "JAVA_JDBC_URL_001" for f in java.findings)
    assert any(f.rule_id == "NODE_PRISMA_QUERY_RAW_001" for f in node.findings)
    assert any(f.rule_id == "CSHARP_FROM_SQL_RAW_001" for f in csharp.findings)


def test_new_demo_benchmarks_pass(tmp_path):
    cases = [
        ("data/demo_oracle_preview", "data/benchmark/oracle_expected_findings.json", "oracle.md"),
        ("data/demo_mflix_preview", "data/benchmark/mongo_expected_findings.json", "mongo.md"),
        ("data/demo_java_app", "data/benchmark/java_expected_findings.json", "java.md"),
        ("data/demo_node_app", "data/benchmark/node_expected_findings.json", "node.md"),
        ("data/demo_csharp_app", "data/benchmark/csharp_expected_findings.json", "csharp.md"),
    ]
    for code_path, expected_path, report_name in cases:
        result = evaluate_benchmark(code_path, expected_path, tmp_path / report_name)
        assert result.passed
        assert result.recall_percentage == 100.0
        assert result.false_positive_percentage == 0.0
