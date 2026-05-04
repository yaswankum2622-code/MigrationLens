from sqlalchemy import create_engine

DATABASE_URL = "mysql+pymysql://demo_user:demo_password@localhost:3306/sakila"


def make_engine():
    return create_engine(DATABASE_URL, pool_pre_ping=True)
