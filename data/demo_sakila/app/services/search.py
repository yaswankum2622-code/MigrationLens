def search_customers(cursor, term):
    sql = "SELECT * FROM customer WHERE first_name LIKE '%" + term + "%'"
    return cursor.execute(sql)


def search_films(cursor, title):
    query = "SELECT * FROM film WHERE title LIKE '%{}%' LIMIT 20, 10".format(title)
    return cursor.execute(query)


def search_orders(cursor, status):
    stmt = "SELECT * FROM `orders` WHERE status = '%s'" % status
    return cursor.execute(stmt)


def search_tags(cursor, tag):
    query = "SELECT * FROM customer WHERE FIND_IN_SET(%s, customer.tags)"
    return cursor.execute(query, (tag,))


def paged_films_with_total(cursor):
    query = "SELECT SQL_CALC_FOUND_ROWS * FROM film ORDER BY title LIMIT 10"
    return cursor.execute(query)


def mixed_case_identifier(cursor):
    query = 'SELECT "CustomerProfile" FROM customer'
    return cursor.execute(query)
