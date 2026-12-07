import os
import psycopg2
from psycopg2 import pool

_connection_pool = None

def get_pool() -> pool.ThreadedConnectionPool:
    global _connection_pool
    if _connection_pool is None or _connection_pool.closed:
        dsn = os.environ.get(
            'DATABASE_URL',
            'postgresql://postgres:postgres@localhost:5432/cinema'
        )
        _connection_pool = pool.ThreadedConnectionPool(
            minconn=2, maxconn=10, dsn=dsn
        )
    return _connection_pool

def get_connection():
    return get_pool().getconn()

def release_connection(conn):
    get_pool().putconn(conn)

def close_pool():
    global _connection_pool
    if _connection_pool and not _connection_pool.closed:
        _connection_pool.closeall()