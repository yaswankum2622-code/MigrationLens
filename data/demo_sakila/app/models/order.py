from sqlalchemy import Column, MetaData, Table, func
from sqlalchemy.dialects.mysql import INTEGER, LONGBLOB, MEDIUMTEXT, TINYINT

metadata = MetaData()

orders = Table(
    "orders",
    metadata,
    Column("order_id", INTEGER(unsigned=True), primary_key=True),
    Column("customer_id", INTEGER(unsigned=True), nullable=False),
    Column("active", TINYINT(1), nullable=False),
    mysql_charset="utf8mb4",
    mysql_engine="InnoDB",
)


def order_status_rollup(session):
    query = session.query(func.group_concat(orders.c.status))
    return query.all()


MYSQL_ARCHIVE_TYPES = (MEDIUMTEXT, LONGBLOB)
