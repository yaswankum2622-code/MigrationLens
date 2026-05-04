# Interview Pitch

MigrationLens is a deterministic migration-risk linter for applications moving database-dependent behavior toward PostgreSQL. It finds the application-code risks that schema and data migration tools miss: raw SQL strings, ORM dialect usage, dynamic SQL, stored procedure calls, JSON functions, pagination syntax, and type mismatches.

The current demo ships with benchmark-backed fixtures, 55 YAML rules, readiness scoring, a blast-radius graph, optional schema mapping, and Markdown/JSON/SARIF reports suitable for local and CI workflows.
