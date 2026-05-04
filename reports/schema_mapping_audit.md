# Schema Mapping Audit

- Total findings: 37
- Mapped findings count: 26
- Unmapped findings count: 11

## Top Touched Tables

- `customer`: 11
- `orders`: 8
- `film`: 4
- `payment`: 2
- `actor`: 1
- `film_actor`: 1
- `inventory`: 1
- `rental`: 1

## Top Touched Columns

- `orders.status`: 5
- `customer.first_name`: 5
- `customer.profile`: 4
- `film.title`: 4
- `customer.customer_id`: 3
- `orders.order_id`: 3
- `payment.payment_date`: 2
- `customer.email`: 2
- `customer.last_name`: 2
- `actor.actor_id`: 1

## Routines Touched

- `rewards.calculate_tier`: 1

## Mapping Confidence Summary

- Min: 0.45
- Max: 0.9
- Average: 0.777

## Warnings

- sqlglot table extraction failed: Required keyword: 'this' missing for <class 'sqlglot.expressions.core.Mod'>. Line 4, Col: 12.
  le, '$.city') AS city
    FROM customer
    WHERE JSON_EXTRACT(customer.profile, '$.city') = %s
    ORDER BY customer_id
    LIMIT 20, 10
- sqlglot table extraction failed: Required keyword: 'this' missing for <class 'sqlglot.expressions.core.Mod'>. Line 1, Col: 44.
  SELECT * FROM customer WHERE FIND_IN_SET(%s, customer.tags)

## Mapping Details

| Rule | File | Line | Tables | Columns | Routines | Confidence | Method |
|---|---|---:|---|---|---|---:|---|
| MYSQL_CONN_001 | `data\demo_sakila\app\config\database.py` | 3 |  |  |  | 0.0 | none |
| MYSQL_ORM_SQLA_002 | `data\demo_sakila\app\models\order.py` | 2 |  |  |  | 0.0 | none |
| MYSQL_ORM_SQLA_003 | `data\demo_sakila\app\models\order.py` | 2 |  |  |  | 0.0 | none |
| MYSQL_ORM_SQLA_004 | `data\demo_sakila\app\models\order.py` | 2 |  |  |  | 0.0 | none |
| MYSQL_TABLE_001 | `data\demo_sakila\app\models\order.py` | 12 |  |  |  | 0.0 | none |
| MYSQL_TABLE_002 | `data\demo_sakila\app\models\order.py` | 13 |  |  |  | 0.0 | none |
| MYSQL_AGG_001 | `data\demo_sakila\app\models\order.py` | 18 | orders | orders.status |  | 0.7 | schema_name_match |
| MYSQL_ORM_SQLA_001 | `data\demo_sakila\app\models\order.py` | 18 | orders | orders.status |  | 0.7 | schema_name_match |
| MYSQL_AGG_001 | `data\demo_sakila\app\reports\sales.py` | 5 | actor, customer, film_actor, inventory, rental | actor.actor_id, actor.name, customer.customer_id, film_actor.actor_id, film_actor.film_id, inventory.film_id, inventory.inventory_id, rental.customer_id, rental.inventory_id |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_PROC_001 | `data\demo_sakila\app\reports\sales.py` | 20 |  |  | rewards.calculate_tier | 0.7 | routine_call |
| MYSQL_FUNC_004 | `data\demo_sakila\app\reports\sales.py` | 25 | payment | payment.payment_date |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_TIME_002 | `data\demo_sakila\app\reports\sales.py` | 25 | payment | payment.payment_date |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_JSON_001 | `data\demo_sakila\app\routes\customer.py` | 2 | customer | customer.customer_id, customer.first_name, customer.profile |  | 0.6 | regex+schema_name_match |
| MYSQL_LIMIT_001 | `data\demo_sakila\app\routes\customer.py` | 2 | customer | customer.customer_id, customer.first_name, customer.profile |  | 0.6 | regex+schema_name_match |
| MYSQL_IDENT_001 | `data\demo_sakila\app\routes\customer.py` | 13 | orders | orders.order_id |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_DATE_001 | `data\demo_sakila\app\routes\customer.py` | 18 | customer | customer.created_at |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_JSON_002 | `data\demo_sakila\app\routes\customer.py` | 23 | customer | customer.profile |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_JSON_003 | `data\demo_sakila\app\routes\customer.py` | 23 | customer | customer.profile |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_FUNC_001 | `data\demo_sakila\app\routes\customer.py` | 32 | customer | customer.email, customer.first_name, customer.last_name |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_FUNC_002 | `data\demo_sakila\app\routes\customer.py` | 32 | customer | customer.email, customer.first_name, customer.last_name |  | 0.9 | sqlglot+regex+schema_name_match |
| DYNAMIC_SQL_001 | `data\demo_sakila\app\routes\customer.py` | 13 | orders | orders.order_id |  | 0.7 | regex+schema_name_match |
| MYSQL_IDENT_001 | `data\demo_sakila\app\routes\customer.py` | 13 | orders | orders.order_id |  | 0.7 | regex+schema_name_match |
| MYSQL_TYPE_001 | `data\demo_sakila\app\services\schema_checks.py` | 2 |  |  |  | 0.0 | none |
| MYSQL_TYPE_002 | `data\demo_sakila\app\services\schema_checks.py` | 2 |  |  |  | 0.0 | none |
| MYSQL_TYPE_003 | `data\demo_sakila\app\services\schema_checks.py` | 2 |  |  |  | 0.0 | none |
| MYSQL_PROC_002 | `data\demo_sakila\app\services\schema_checks.py` | 13 |  |  |  | 0.0 | none |
| MYSQL_TIME_002 | `data\demo_sakila\app\services\schema_checks.py` | 13 |  |  |  | 0.0 | none |
| MYSQL_LIMIT_001 | `data\demo_sakila\app\services\search.py` | 7 | film | film.title |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_IDENT_001 | `data\demo_sakila\app\services\search.py` | 12 | orders | orders.status |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_FUNC_003 | `data\demo_sakila\app\services\search.py` | 17 | customer |  |  | 0.45 | regex+schema_name_match |
| MYSQL_PAGINATION_002 | `data\demo_sakila\app\services\search.py` | 22 | film | film.title |  | 0.9 | sqlglot+regex+schema_name_match |
| MYSQL_CASE_001 | `data\demo_sakila\app\services\search.py` | 27 | customer |  |  | 0.75 | sqlglot+regex |
| DYNAMIC_SQL_001 | `data\demo_sakila\app\services\search.py` | 2 | customer | customer.first_name |  | 0.7 | regex+schema_name_match |
| DYNAMIC_SQL_001 | `data\demo_sakila\app\services\search.py` | 7 | film | film.title |  | 0.7 | regex+schema_name_match |
| MYSQL_LIMIT_001 | `data\demo_sakila\app\services\search.py` | 7 | film | film.title |  | 0.7 | regex+schema_name_match |
| DYNAMIC_SQL_001 | `data\demo_sakila\app\services\search.py` | 12 | orders | orders.status |  | 0.7 | regex+schema_name_match |
| MYSQL_IDENT_001 | `data\demo_sakila\app\services\search.py` | 12 | orders | orders.status |  | 0.7 | regex+schema_name_match |