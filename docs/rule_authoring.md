# Rule Authoring

Rules live in `migrationlens/rules/catalog/*.yml`.

Required fields:

```yaml
rule_id: MYSQL_EXAMPLE_001
name: Short rule name
category: SQL dialect incompatibility
severity: high
risk_level: MIGHT_BREAK
pattern: EXAMPLE_FUNCTION
match_type: contains
explanation: Why this is risky during PostgreSQL migration.
postgres_fix: Suggested PostgreSQL rewrite or review action.
base_score: 60
confidence: 0.9
references:
  - https://www.postgresql.org/docs/current/
source_dialect: mysql
test_fixtures:
  - name: positive_example
    input: "SELECT EXAMPLE_FUNCTION(col) FROM t"
    expected_finding: true
  - name: negative_example
    input: "SELECT standard_function(col) FROM t"
    expected_finding: false
```

`source_dialect` is optional. Use it for rules that should only run on dialect-tagged touchpoints such as `oracle`, `mongodb`, `java`, `node`, or `csharp`. Leave it unset for general MySQL/Python rules that should also detect MySQL SQL embedded in Java, Node/TypeScript, or C# demo code.

Supported match types:

- `contains`
- `regex`
- `orm_call`
- `import_statement`
- `connection_url`
- `table_option`
- `dynamic_sql`

Rule IDs should be stable once released. Add tests and benchmark expectations when a new rule is demonstrated by the demo app.
