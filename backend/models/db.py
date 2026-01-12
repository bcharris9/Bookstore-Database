"""Connection helpers for MySQL using a per-request Flask `g` handle."""

import pymysql
from flask import g
from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB

def get_db():
    """Lazily open a new connection and stash it on Flask's `g`."""
    if "db" not in g:
        g.db = pymysql.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DB,
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=0.5,
            read_timeout=0.5,
            write_timeout=0.5
        )
    return g.db

def init_db():
    """
    Flask calls this once during app startup.
    We don't actually create tables here (you do that via SQL file).
    But keeping this function allows clean startup logic.
    """
    db = get_db()
    return db

def close_db(exception=None):
    """Close an open connection at teardown, if present."""
    db = g.pop("db", None)
    if db is not None:
        db.close()
