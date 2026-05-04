def list_customers(cursor, city):
    query = """
    SELECT customer_id, first_name, JSON_EXTRACT(customer.profile, '$.city') AS city
    FROM customer
    WHERE JSON_EXTRACT(customer.profile, '$.city') = %s
    ORDER BY customer_id
    LIMIT 20, 10
    """
    return cursor.execute(query, (city,))


def load_order(cursor, order_id):
    sql = f"SELECT * FROM `orders` WHERE order_id = {order_id}"
    return cursor.execute(sql)


def inactive_customers(cursor):
    sql = "SELECT * FROM customer WHERE created_at = '0000-00-00'"
    return cursor.execute(sql)


def profile_filters(cursor):
    query = """
    SELECT JSON_UNQUOTE(JSON_OBJECT('city', 'Pune')) AS city_text
    FROM customer
    WHERE JSON_CONTAINS(customer.profile, JSON_OBJECT('city', 'Pune'))
    """
    return cursor.execute(query)


def customer_name_fallback(cursor):
    query = """
    SELECT IFNULL(customer.email, 'unknown') AS email,
           CONCAT_WS(' ', customer.first_name, customer.last_name) AS full_name
    FROM customer
    """
    return cursor.execute(query)
