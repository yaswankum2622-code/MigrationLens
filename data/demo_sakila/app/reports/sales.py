from sqlalchemy import text


def actor_rollup(session):
    stmt = text(
        """
        SELECT c.customer_id, GROUP_CONCAT(a.name ORDER BY a.name SEPARATOR ',') AS actors
        FROM customer c
        JOIN rental r ON r.customer_id = c.customer_id
        JOIN inventory i ON i.inventory_id = r.inventory_id
        JOIN film_actor fa ON fa.film_id = i.film_id
        JOIN actor a ON a.actor_id = fa.actor_id
        GROUP BY c.customer_id
        """
    )
    return session.execute(stmt)


def call_rewards(cursor, customer_id):
    query = "CALL rewards.calculate_tier(%s)"
    return cursor.execute(query, (customer_id,))


def payment_export(cursor):
    query = """
    SELECT DATE_FORMAT(payment.payment_date, '%Y-%m-%d') AS paid_on,
           NOW() AS exported_at,
           SYSDATE() AS mysql_clock
    FROM payment
    """
    return cursor.execute(query)
