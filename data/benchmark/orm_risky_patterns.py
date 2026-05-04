from sqlalchemy import func
from sqlalchemy.dialects.mysql import INTEGER, TINYINT


def rollup(session, orders):
    return session.query(func.group_concat(orders.c.status)).all()


MYSQL_TYPES = (INTEGER, TINYINT)
