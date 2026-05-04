# MigrationLens Report

## Scan Summary

- Code path: `data\demo_sakila\app`
- Files scanned: 6
- Touchpoints found: 26
- Findings found: 37
- Readiness score: 15.4
- Status: Not ready for cutover

## Severity Counts

- Critical: 11
- High: 17
- Medium: 9
- Low: 0

## Top Risky Files

- `data\demo_sakila\app\routes\customer.py`: 10 findings
- `data\demo_sakila\app\services\search.py`: 10 findings
- `data\demo_sakila\app\models\order.py`: 7 findings
- `data\demo_sakila\app\services\schema_checks.py`: 5 findings
- `data\demo_sakila\app\reports\sales.py`: 4 findings

## Security Summary

- Security redaction enabled: True
- Redaction count: 5
- Redaction types: database_url

## LLM Summary

- LLM enabled: False
- LLM model: n/a
- Improved findings: 0
- Fallback used: True
- Redaction count before LLM: 0

## Validation Summary

- Validation mode: sqlglot
- Requested validation mode: sqlglot
- Validated fixes: 22
- Needs review: 15
- Failed validation: 0
- Postgres sandbox available: False
- Postgres sandbox used: False

### Sandbox Warnings

- None.

## Findings Table

| Severity | Rule | File | Line | Category | Risk Score | Validation |
|---|---|---|---:|---|---:|---|
| critical | MYSQL_CONN_001 | `data\demo_sakila\app\config\database.py` | 3 | Connection URL | 86 | VALIDATED |
| critical | MYSQL_JSON_001 | `data\demo_sakila\app\routes\customer.py` | 2 | JSON function mismatch | 82 | VALIDATED |
| critical | MYSQL_LIMIT_001 | `data\demo_sakila\app\routes\customer.py` | 2 | Pagination syntax issue | 81 | VALIDATED |
| critical | MYSQL_LIMIT_001 | `data\demo_sakila\app\services\search.py` | 7 | Pagination syntax issue | 81 | VALIDATED |
| critical | MYSQL_AGG_001 | `data\demo_sakila\app\models\order.py` | 18 | Unsupported function | 77 | VALIDATED |
| critical | MYSQL_ORM_SQLA_001 | `data\demo_sakila\app\models\order.py` | 18 | ORM migration risk | 77 | VALIDATED |
| critical | MYSQL_AGG_001 | `data\demo_sakila\app\reports\sales.py` | 5 | Unsupported function | 77 | VALIDATED |
| critical | MYSQL_LIMIT_001 | `data\demo_sakila\app\services\search.py` | 7 | Pagination syntax issue | 73 | VALIDATED |
| critical | MYSQL_FUNC_003 | `data\demo_sakila\app\services\search.py` | 17 | Unsupported function | 71 | VALIDATED |
| critical | MYSQL_DATE_001 | `data\demo_sakila\app\routes\customer.py` | 18 | Date/time behavior risk | 67 | VALIDATED |
| critical | MYSQL_PAGINATION_002 | `data\demo_sakila\app\services\search.py` | 22 | Pagination syntax issue | 66 | VALIDATED |
| high | MYSQL_PROC_002 | `data\demo_sakila\app\services\schema_checks.py` | 13 | Stored procedure risk | 64 | NEEDS_REVIEW |
| high | MYSQL_JSON_003 | `data\demo_sakila\app\routes\customer.py` | 23 | JSON function mismatch | 62 | VALIDATED |
| high | MYSQL_IDENT_001 | `data\demo_sakila\app\routes\customer.py` | 13 | Identifier quoting issue | 61 | VALIDATED |
| high | MYSQL_JSON_002 | `data\demo_sakila\app\routes\customer.py` | 23 | JSON function mismatch | 61 | VALIDATED |
| high | MYSQL_IDENT_001 | `data\demo_sakila\app\services\search.py` | 12 | Identifier quoting issue | 61 | VALIDATED |
| high | MYSQL_FUNC_001 | `data\demo_sakila\app\routes\customer.py` | 32 | Unsupported function | 60 | VALIDATED |
| high | MYSQL_TYPE_002 | `data\demo_sakila\app\services\schema_checks.py` | 2 | Data type mismatch | 58 | NEEDS_REVIEW |
| high | MYSQL_PROC_001 | `data\demo_sakila\app\reports\sales.py` | 20 | Stored procedure risk | 57 | NEEDS_REVIEW |
| high | MYSQL_TYPE_003 | `data\demo_sakila\app\services\schema_checks.py` | 2 | Data type mismatch | 57 | NEEDS_REVIEW |
| high | MYSQL_TYPE_001 | `data\demo_sakila\app\services\schema_checks.py` | 2 | Data type mismatch | 56 | NEEDS_REVIEW |
| high | MYSQL_FUNC_004 | `data\demo_sakila\app\reports\sales.py` | 25 | Date/time behavior risk | 55 | VALIDATED |
| high | MYSQL_IDENT_001 | `data\demo_sakila\app\routes\customer.py` | 13 | Identifier quoting issue | 55 | VALIDATED |
| high | MYSQL_IDENT_001 | `data\demo_sakila\app\services\search.py` | 12 | Identifier quoting issue | 55 | VALIDATED |
| high | MYSQL_ORM_SQLA_002 | `data\demo_sakila\app\models\order.py` | 2 | ORM migration risk | 53 | NEEDS_REVIEW |
| medium | MYSQL_ORM_SQLA_003 | `data\demo_sakila\app\models\order.py` | 2 | ORM migration risk | 49 | NEEDS_REVIEW |
| medium | MYSQL_ORM_SQLA_004 | `data\demo_sakila\app\models\order.py` | 2 | ORM migration risk | 49 | NEEDS_REVIEW |
| medium | MYSQL_FUNC_002 | `data\demo_sakila\app\routes\customer.py` | 32 | Unsupported function | 40 | VALIDATED |
| medium | MYSQL_TABLE_001 | `data\demo_sakila\app\models\order.py` | 12 | MySQL table option | 38 | NEEDS_REVIEW |
| medium | MYSQL_TABLE_002 | `data\demo_sakila\app\models\order.py` | 13 | MySQL table option | 38 | NEEDS_REVIEW |
| medium | MYSQL_TIME_002 | `data\demo_sakila\app\services\schema_checks.py` | 13 | Date/time behavior risk | 38 | VALIDATED |
| medium | MYSQL_CASE_001 | `data\demo_sakila\app\services\search.py` | 27 | Case sensitivity | 38 | NEEDS_REVIEW |
| high | DYNAMIC_SQL_001 | `data\demo_sakila\app\routes\customer.py` | 13 | Dynamic SQL risk | 37 | NEEDS_REVIEW |
| medium | DYNAMIC_SQL_001 | `data\demo_sakila\app\services\search.py` | 2 | Dynamic SQL risk | 37 | NEEDS_REVIEW |
| high | DYNAMIC_SQL_001 | `data\demo_sakila\app\services\search.py` | 7 | Dynamic SQL risk | 37 | NEEDS_REVIEW |
| high | DYNAMIC_SQL_001 | `data\demo_sakila\app\services\search.py` | 12 | Dynamic SQL risk | 37 | NEEDS_REVIEW |
| medium | MYSQL_TIME_002 | `data\demo_sakila\app\reports\sales.py` | 25 | Date/time behavior risk | 32 | VALIDATED |

## Detailed Findings

### MYSQL_CONN_001 - Connection URL

- Location: `data\demo_sakila\app\config\database.py:3`
- Function: `<module>`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 86
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
mysql+pymysql://***:***@localhost:3306/sakila
```

**Explanation**

The application is configured to connect through a MySQL driver URL, so it will not connect to PostgreSQL after cutover.

**Suggested PostgreSQL fix**

```sql
postgresql+psycopg2://user:password@host:5432/database
```

### MYSQL_JSON_001 - JSON function mismatch

- Location: `data\demo_sakila\app\routes\customer.py:2`
- Function: `list_customers`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 82
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT customer_id, first_name, JSON_EXTRACT(customer.profile, '$.city') AS city
    FROM customer
    WHERE JSON_EXTRACT(customer.profile, '$.city') = %s
    ORDER BY customer_id
    LIMIT 20, 10
```

**Explanation**

MySQL JSON_EXTRACT returns JSON values and uses path syntax that does not directly map to PostgreSQL JSONB operators.

**Suggested PostgreSQL fix**

```sql
customer.profile ->> 'city'
```

### MYSQL_LIMIT_001 - Pagination syntax issue

- Location: `data\demo_sakila\app\routes\customer.py:2`
- Function: `list_customers`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 81
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT customer_id, first_name, JSON_EXTRACT(customer.profile, '$.city') AS city
    FROM customer
    WHERE JSON_EXTRACT(customer.profile, '$.city') = %s
    ORDER BY customer_id
    LIMIT 20, 10
```

**Explanation**

MySQL accepts LIMIT offset,count, while PostgreSQL expects LIMIT count OFFSET offset.

**Suggested PostgreSQL fix**

```sql
SELECT * FROM customer LIMIT 10 OFFSET 20
```

### MYSQL_LIMIT_001 - Pagination syntax issue

- Location: `data\demo_sakila\app\services\search.py:7`
- Function: `search_films`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 81
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT * FROM film WHERE title LIKE '%{}%' LIMIT 20, 10
```

**Explanation**

MySQL accepts LIMIT offset,count, while PostgreSQL expects LIMIT count OFFSET offset.

**Suggested PostgreSQL fix**

```sql
SELECT * FROM customer LIMIT 10 OFFSET 20
```

### MYSQL_AGG_001 - Unsupported function

- Location: `data\demo_sakila\app\models\order.py:18`
- Function: `order_status_rollup`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 77
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
func.group_concat(orders.c.status)
```

**Explanation**

GROUP_CONCAT is MySQL-specific. PostgreSQL uses string_agg for string aggregation.

**Suggested PostgreSQL fix**

```sql
string_agg(actor.name, ',')
```

### MYSQL_ORM_SQLA_001 - ORM migration risk

- Location: `data\demo_sakila\app\models\order.py:18`
- Function: `order_status_rollup`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 77
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
func.group_concat(orders.c.status)
```

**Explanation**

SQLAlchemy will emit MySQL GROUP_CONCAT from func.group_concat; PostgreSQL expects string_agg.

**Suggested PostgreSQL fix**

```sql
func.string_agg(Order.status, ',')
```

### MYSQL_AGG_001 - Unsupported function

- Location: `data\demo_sakila\app\reports\sales.py:5`
- Function: `actor_rollup`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 77
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT c.customer_id, GROUP_CONCAT(a.name ORDER BY a.name SEPARATOR ',') AS actors
        FROM customer c
        JOIN rental r ON r.customer_id = c.customer_id
        JOIN inventory i ON i.inventory_id = r.inventory_id
        JOIN film_actor fa ON fa.film_id = i.film_id
        JOIN actor a ON a.actor_id = fa.actor_id
        GROUP BY c.customer_id
```

**Explanation**

GROUP_CONCAT is MySQL-specific. PostgreSQL uses string_agg for string aggregation.

**Suggested PostgreSQL fix**

```sql
string_agg(actor.name, ',')
```

### MYSQL_LIMIT_001 - Pagination syntax issue

- Location: `data\demo_sakila\app\services\search.py:7`
- Function: `search_films`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 73
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
"SELECT * FROM film WHERE title LIKE '%{}%' LIMIT 20, 10".format(title)
```

**Explanation**

MySQL accepts LIMIT offset,count, while PostgreSQL expects LIMIT count OFFSET offset.

**Suggested PostgreSQL fix**

```sql
SELECT * FROM customer LIMIT 10 OFFSET 20
```

### MYSQL_FUNC_003 - Unsupported function

- Location: `data\demo_sakila\app\services\search.py:17`
- Function: `search_tags`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 71
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT * FROM customer WHERE FIND_IN_SET(%s, customer.tags)
```

**Explanation**

FIND_IN_SET is MySQL-specific and usually indicates comma-separated values that need array, join table, or string_to_array handling in PostgreSQL.

**Suggested PostgreSQL fix**

```sql
'vip' = ANY(string_to_array(customer.tags, ','))
```

### MYSQL_DATE_001 - Date/time behavior risk

- Location: `data\demo_sakila\app\routes\customer.py:18`
- Function: `inactive_customers`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 67
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT * FROM customer WHERE created_at = '0000-00-00'
```

**Explanation**

MySQL can store zero dates in permissive modes, but PostgreSQL rejects invalid date literals.

**Suggested PostgreSQL fix**

```sql
NULL
```

### MYSQL_PAGINATION_002 - Pagination syntax issue

- Location: `data\demo_sakila\app\services\search.py:22`
- Function: `paged_films_with_total`
- Severity: critical
- Risk level: WILL_BREAK
- Risk score: 66
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT SQL_CALC_FOUND_ROWS * FROM film ORDER BY title LIMIT 10
```

**Explanation**

SQL_CALC_FOUND_ROWS is MySQL-specific and removed from modern MySQL guidance; PostgreSQL needs a separate count query or window count.

**Suggested PostgreSQL fix**

```sql
COUNT(*) OVER () AS total_count
```

### MYSQL_PROC_002 - Stored procedure risk

- Location: `data\demo_sakila\app\services\schema_checks.py:13`
- Function: `procedure_body_example`
- Severity: high
- Risk level: REVIEW_REQUIRED
- Risk score: 64
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
DELIMITER //
    CREATE PROCEDURE rewards.recalculate()
    BEGIN
      SELECT NOW();
    END //
    DELIMITER ;
```

**Explanation**

MySQL procedure bodies use syntax, delimiters, variables, and control flow that require explicit PL/pgSQL migration review.

**Suggested PostgreSQL fix**

```sql
Rewrite the procedure body as PL/pgSQL and validate behavior with migration tests.
```

### MYSQL_JSON_003 - JSON function mismatch

- Location: `data\demo_sakila\app\routes\customer.py:23`
- Function: `profile_filters`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 62
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT JSON_UNQUOTE(JSON_OBJECT('city', 'Pune')) AS city_text
    FROM customer
    WHERE JSON_CONTAINS(customer.profile, JSON_OBJECT('city', 'Pune'))
```

**Explanation**

JSON_CONTAINS is MySQL-specific; PostgreSQL JSONB containment uses the @> operator with jsonb values.

**Suggested PostgreSQL fix**

```sql
customer.profile @> '{"city":"Pune"}'::jsonb
```

### MYSQL_IDENT_001 - Identifier quoting issue

- Location: `data\demo_sakila\app\routes\customer.py:13`
- Function: `load_order`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 61
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT * FROM `orders` WHERE order_id = {expr}
```

**Explanation**

Backtick-quoted identifiers are MySQL-specific and fail in PostgreSQL unless rewritten.

**Suggested PostgreSQL fix**

```sql
"orders"
```

### MYSQL_JSON_002 - JSON function mismatch

- Location: `data\demo_sakila\app\routes\customer.py:23`
- Function: `profile_filters`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 61
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT JSON_UNQUOTE(JSON_OBJECT('city', 'Pune')) AS city_text
    FROM customer
    WHERE JSON_CONTAINS(customer.profile, JSON_OBJECT('city', 'Pune'))
```

**Explanation**

JSON_UNQUOTE is MySQL-specific JSON text extraction behavior; PostgreSQL usually uses ->> or

**Suggested PostgreSQL fix**

```sql
customer.profile ->> 'city'
```

### MYSQL_IDENT_001 - Identifier quoting issue

- Location: `data\demo_sakila\app\services\search.py:12`
- Function: `search_orders`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 61
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT * FROM `orders` WHERE status = '%s'
```

**Explanation**

Backtick-quoted identifiers are MySQL-specific and fail in PostgreSQL unless rewritten.

**Suggested PostgreSQL fix**

```sql
"orders"
```

### MYSQL_FUNC_001 - Unsupported function

- Location: `data\demo_sakila\app\routes\customer.py:32`
- Function: `customer_name_fallback`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 60
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT IFNULL(customer.email, 'unknown') AS email,
           CONCAT_WS(' ', customer.first_name, customer.last_name) AS full_name
    FROM customer
```

**Explanation**

IFNULL is MySQL-specific. PostgreSQL supports the standard COALESCE expression for null fallback behavior.

**Suggested PostgreSQL fix**

```sql
COALESCE(customer.email, 'unknown')
```

### MYSQL_TYPE_002 - Data type mismatch

- Location: `data\demo_sakila\app\services\schema_checks.py:2`
- Function: `mysql_type_migration_notes`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 58
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
CREATE TABLE migration_probe (
      active TINYINT(1) NOT NULL DEFAULT 1,
      status ENUM('new','paid','shipped','cancelled') NOT NULL,
      customer_id INT UNSIGNED NOT NULL
    )
```

**Explanation**

MySQL inline ENUM definitions need an explicit PostgreSQL enum type, check constraint, or lookup table migration decision.

**Suggested PostgreSQL fix**

```sql
CREATE TYPE order_status AS ENUM ('new', 'paid', 'shipped', 'cancelled')
```

### MYSQL_PROC_001 - Stored procedure risk

- Location: `data\demo_sakila\app\reports\sales.py:20`
- Function: `call_rewards`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 57
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
CALL rewards.calculate_tier(%s)
```

**Explanation**

Stored procedure calls often rely on MySQL procedure syntax, transaction behavior, and routine bodies that need PL/pgSQL review.

**Suggested PostgreSQL fix**

```sql
Review and rewrite rewards.calculate_tier in PL/pgSQL, then call it with PostgreSQL function or procedure syntax.
```

### MYSQL_TYPE_003 - Data type mismatch

- Location: `data\demo_sakila\app\services\schema_checks.py:2`
- Function: `mysql_type_migration_notes`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 57
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
CREATE TABLE migration_probe (
      active TINYINT(1) NOT NULL DEFAULT 1,
      status ENUM('new','paid','shipped','cancelled') NOT NULL,
      customer_id INT UNSIGNED NOT NULL
    )
```

**Explanation**

PostgreSQL does not support unsigned integer types; range checks or wider integer types are usually required.

**Suggested PostgreSQL fix**

```sql
customer_id bigint CHECK (customer_id >= 0)
```

### MYSQL_TYPE_001 - Data type mismatch

- Location: `data\demo_sakila\app\services\schema_checks.py:2`
- Function: `mysql_type_migration_notes`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 56
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
CREATE TABLE migration_probe (
      active TINYINT(1) NOT NULL DEFAULT 1,
      status ENUM('new','paid','shipped','cancelled') NOT NULL,
      customer_id INT UNSIGNED NOT NULL
    )
```

**Explanation**

MySQL TINYINT(1) is often used as a boolean convention, while PostgreSQL has a native boolean type.

**Suggested PostgreSQL fix**

```sql
active boolean NOT NULL DEFAULT true
```

### MYSQL_FUNC_004 - Date/time behavior risk

- Location: `data\demo_sakila\app\reports\sales.py:25`
- Function: `payment_export`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 55
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT DATE_FORMAT(payment.payment_date, '%Y-%m-%d') AS paid_on,
           NOW() AS exported_at,
           SYSDATE() AS mysql_clock
    FROM payment
```

**Explanation**

DATE_FORMAT uses MySQL format tokens. PostgreSQL uses to_char with different formatting tokens.

**Suggested PostgreSQL fix**

```sql
to_char(payment.payment_date, 'YYYY-MM-DD')
```

### MYSQL_IDENT_001 - Identifier quoting issue

- Location: `data\demo_sakila\app\routes\customer.py:13`
- Function: `load_order`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 55
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
f"SELECT * FROM `orders` WHERE order_id = {order_id}"
```

**Explanation**

Backtick-quoted identifiers are MySQL-specific and fail in PostgreSQL unless rewritten.

**Suggested PostgreSQL fix**

```sql
"orders"
```

### MYSQL_IDENT_001 - Identifier quoting issue

- Location: `data\demo_sakila\app\services\search.py:12`
- Function: `search_orders`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 55
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
"SELECT * FROM `orders` WHERE status = '%s'" % status
```

**Explanation**

Backtick-quoted identifiers are MySQL-specific and fail in PostgreSQL unless rewritten.

**Suggested PostgreSQL fix**

```sql
"orders"
```

### MYSQL_ORM_SQLA_002 - ORM migration risk

- Location: `data\demo_sakila\app\models\order.py:2`
- Function: `<module>`
- Severity: high
- Risk level: MIGHT_BREAK
- Risk score: 53
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
from sqlalchemy.dialects.mysql import INTEGER, LONGBLOB, MEDIUMTEXT, TINYINT
```

**Explanation**

MySQL dialect-specific SQLAlchemy types can encode MySQL-only behavior and DDL.

**Suggested PostgreSQL fix**

```sql
Replace MySQL dialect imports with portable SQLAlchemy types or PostgreSQL dialect types.
```

### MYSQL_ORM_SQLA_003 - ORM migration risk

- Location: `data\demo_sakila\app\models\order.py:2`
- Function: `<module>`
- Severity: medium
- Risk level: MIGHT_BREAK
- Risk score: 49
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
from sqlalchemy.dialects.mysql import INTEGER, LONGBLOB, MEDIUMTEXT, TINYINT
```

**Explanation**

SQLAlchemy MySQL TINYINT usage often encodes boolean or tiny integer assumptions that should be mapped to Boolean or SmallInteger.

**Suggested PostgreSQL fix**

```sql
Use sqlalchemy.Boolean or sqlalchemy.SmallInteger based on the domain semantics.
```

### MYSQL_ORM_SQLA_004 - ORM migration risk

- Location: `data\demo_sakila\app\models\order.py:2`
- Function: `<module>`
- Severity: medium
- Risk level: MIGHT_BREAK
- Risk score: 49
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
from sqlalchemy.dialects.mysql import INTEGER, LONGBLOB, MEDIUMTEXT, TINYINT
```

**Explanation**

MySQL MEDIUMTEXT and LONGBLOB are dialect-specific SQLAlchemy types; PostgreSQL generally uses Text and LargeBinary/bytea.

**Suggested PostgreSQL fix**

```sql
Use sqlalchemy.Text or sqlalchemy.LargeBinary for PostgreSQL-compatible models.
```

### MYSQL_FUNC_002 - Unsupported function

- Location: `data\demo_sakila\app\routes\customer.py:32`
- Function: `customer_name_fallback`
- Severity: medium
- Risk level: MIGHT_BREAK
- Risk score: 40
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT IFNULL(customer.email, 'unknown') AS email,
           CONCAT_WS(' ', customer.first_name, customer.last_name) AS full_name
    FROM customer
```

**Explanation**

CONCAT_WS exists in PostgreSQL, but separator, null handling, and type coercion should be reviewed during migration.

**Suggested PostgreSQL fix**

```sql
concat_ws(' ', customer.first_name, customer.last_name)
```

### MYSQL_TABLE_001 - MySQL table option

- Location: `data\demo_sakila\app\models\order.py:12`
- Function: `<module>`
- Severity: medium
- Risk level: MIGHT_BREAK
- Risk score: 38
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
mysql_charset=utf8mb4
```

**Explanation**

mysql_charset is a MySQL-only SQLAlchemy table option and is ignored or invalid for PostgreSQL DDL.

**Suggested PostgreSQL fix**

```sql
Remove mysql_charset and rely on the PostgreSQL database encoding.
```

### MYSQL_TABLE_002 - MySQL table option

- Location: `data\demo_sakila\app\models\order.py:13`
- Function: `<module>`
- Severity: medium
- Risk level: MIGHT_BREAK
- Risk score: 38
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
mysql_engine=InnoDB
```

**Explanation**

mysql_engine is specific to MySQL storage engines and has no PostgreSQL equivalent.

**Suggested PostgreSQL fix**

```sql
Remove mysql_engine from SQLAlchemy table options.
```

### MYSQL_TIME_002 - Date/time behavior risk

- Location: `data\demo_sakila\app\services\schema_checks.py:13`
- Function: `procedure_body_example`
- Severity: medium
- Risk level: REVIEW_REQUIRED
- Risk score: 38
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
DELIMITER //
    CREATE PROCEDURE rewards.recalculate()
    BEGIN
      SELECT NOW();
    END //
    DELIMITER ;
```

**Explanation**

MySQL NOW and SYSDATE can differ in evaluation timing and timezone assumptions; PostgreSQL timestamp functions should be reviewed.

**Suggested PostgreSQL fix**

```sql
CURRENT_TIMESTAMP
```

### MYSQL_CASE_001 - Case sensitivity

- Location: `data\demo_sakila\app\services\search.py:27`
- Function: `mixed_case_identifier`
- Severity: medium
- Risk level: MIGHT_BREAK
- Risk score: 38
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT "CustomerProfile" FROM customer
```

**Explanation**

Quoted mixed-case identifiers remain case-sensitive in PostgreSQL and often break code expecting case-insensitive lookup.

**Suggested PostgreSQL fix**

```sql
Use unquoted lowercase identifiers such as customer_profile.
```

### DYNAMIC_SQL_001 - Dynamic SQL risk

- Location: `data\demo_sakila\app\routes\customer.py:13`
- Function: `load_order`
- Severity: high
- Risk level: REVIEW_REQUIRED
- Risk score: 37
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
f"SELECT * FROM `orders` WHERE order_id = {order_id}"
```

**Explanation**

Dynamic SQL assembled at runtime can hide dialect-specific syntax and increases migration review risk.

**Suggested PostgreSQL fix**

```sql
Use parameterized SQL and add migration tests for the generated query.
```

### DYNAMIC_SQL_001 - Dynamic SQL risk

- Location: `data\demo_sakila\app\services\search.py:2`
- Function: `search_customers`
- Severity: medium
- Risk level: REVIEW_REQUIRED
- Risk score: 37
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
"SELECT * FROM customer WHERE first_name LIKE '%" + term + "%'"
```

**Explanation**

Dynamic SQL assembled at runtime can hide dialect-specific syntax and increases migration review risk.

**Suggested PostgreSQL fix**

```sql
Use parameterized SQL and add migration tests for the generated query.
```

### DYNAMIC_SQL_001 - Dynamic SQL risk

- Location: `data\demo_sakila\app\services\search.py:7`
- Function: `search_films`
- Severity: high
- Risk level: REVIEW_REQUIRED
- Risk score: 37
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
"SELECT * FROM film WHERE title LIKE '%{}%' LIMIT 20, 10".format(title)
```

**Explanation**

Dynamic SQL assembled at runtime can hide dialect-specific syntax and increases migration review risk.

**Suggested PostgreSQL fix**

```sql
Use parameterized SQL and add migration tests for the generated query.
```

### DYNAMIC_SQL_001 - Dynamic SQL risk

- Location: `data\demo_sakila\app\services\search.py:12`
- Function: `search_orders`
- Severity: high
- Risk level: REVIEW_REQUIRED
- Risk score: 37
- Validation: NEEDS_REVIEW
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
"SELECT * FROM `orders` WHERE status = '%s'" % status
```

**Explanation**

Dynamic SQL assembled at runtime can hide dialect-specific syntax and increases migration review risk.

**Suggested PostgreSQL fix**

```sql
Use parameterized SQL and add migration tests for the generated query.
```

### MYSQL_TIME_002 - Date/time behavior risk

- Location: `data\demo_sakila\app\reports\sales.py:25`
- Function: `payment_export`
- Severity: medium
- Risk level: REVIEW_REQUIRED
- Risk score: 32
- Validation: VALIDATED
- Touched tables: None
- Touched columns: None
- Touched routines: None

**Risky pattern**

```sql
SELECT DATE_FORMAT(payment.payment_date, '%Y-%m-%d') AS paid_on,
           NOW() AS exported_at,
           SYSDATE() AS mysql_clock
    FROM payment
```

**Explanation**

MySQL NOW and SYSDATE can differ in evaluation timing and timezone assumptions; PostgreSQL timestamp functions should be reviewed.

**Suggested PostgreSQL fix**

```sql
CURRENT_TIMESTAMP
```

## Limitations

- This MVP scans Python application code with deterministic AST and text rules.
- It does not execute queries against live MySQL or PostgreSQL by default.
- Dynamic SQL is flagged for review because runtime values can change the final query.
- Rule coverage focuses on the demo-ready MySQL-to-PostgreSQL risk catalog.
