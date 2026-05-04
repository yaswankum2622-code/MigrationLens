def by_city(cursor, city):
    query = f"SELECT * FROM customer WHERE city = '{city}'"
    return cursor.execute(query)


def by_status(cursor, status):
    sql = "SELECT * FROM orders WHERE status = '" + status + "'"
    return cursor.execute(sql)
