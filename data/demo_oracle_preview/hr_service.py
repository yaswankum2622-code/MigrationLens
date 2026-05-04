def hierarchy(cursor, manager_id):
    # V2 preview only: Oracle SQL patterns are not full V1 support.
    query = """
    SELECT employee_id, manager_id, LEVEL
    FROM employees
    START WITH manager_id = :manager_id
    CONNECT BY PRIOR employee_id = manager_id
    """
    return cursor.execute(query, {"manager_id": manager_id})


def legacy_payroll_merge(cursor):
    # V2 preview only.
    query = """
    MERGE INTO payroll p
    USING (SELECT employee_id, NVL(bonus, 0) AS bonus FROM employee_bonus) b
    ON (p.employee_id = b.employee_id)
    WHEN MATCHED THEN UPDATE SET p.bonus = DECODE(b.bonus, 0, NULL, b.bonus)
    """
    return cursor.execute(query)


def rownum_probe(cursor):
    query = "SELECT ROWNUM, SYSDATE FROM DUAL"
    return cursor.execute(query)


def legacy_outer_join(cursor):
    query = """
    SELECT e.employee_id, d.department_name
    FROM employees e, departments d
    WHERE e.department_id = d.department_id(+)
    """
    return cursor.execute(query)


def sequence_probe(cursor):
    query = "SELECT employee_seq.NEXTVAL FROM DUAL"
    return cursor.execute(query)


def commission_flag(cursor):
    query = "SELECT NVL2(commission_pct, 'Y', 'N') FROM employees"
    return cursor.execute(query)


def plsql_routine(cursor):
    query = "CREATE OR REPLACE PROCEDURE recalc_bonus AS BEGIN NULL; END;"
    return cursor.execute(query)
