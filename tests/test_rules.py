from migrationlens.parsing.code_parser import parse_python_file
from migrationlens.parsing.dynamic_sql_tracer import trace_dynamic_sql
from migrationlens.parsing.repo_walker import find_python_files
from migrationlens.rules.engine import RuleEngine


def test_rules_load_and_findings_generate():
    engine = RuleEngine()
    assert len(engine.rules) >= 12
    touchpoints = []
    for file_path in find_python_files("data/demo_sakila/app"):
        touchpoints.extend(parse_python_file(file_path))
        touchpoints.extend(trace_dynamic_sql(file_path))
    findings = engine.match(touchpoints)
    rule_ids = {finding.rule_id for finding in findings}
    assert "MYSQL_JSON_001" in rule_ids
    assert "MYSQL_LIMIT_001" in rule_ids
    assert "DYNAMIC_SQL_001" in rule_ids
