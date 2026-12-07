import os

import redis


def create_client(host=None, port=None, db=None):
    return redis.Redis(
        host=host or os.getenv("REDIS_HOST", "localhost"),
        port=int(port or os.getenv("REDIS_PORT", "6379")),
        db=int(db if db is not None else os.getenv("REDIS_DB", "0")),
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=3,
    )


def ping(client):
    try:
        return bool(client.ping())
    except redis.RedisError:
        return False