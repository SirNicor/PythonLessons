import pytest
import redis as redis_module

from app.cache import RedisCache
from app.errors import StorageError
from app.mongodb import create_client, get_database
from app.redis_client import create_client as create_redis_client
from app.repository import MongoRepository
from app.seed import build_seed_movies
from app.service import MovieService


@pytest.fixture(scope="session")
def mongo_client():
    try:
        client = create_client()
    except StorageError:
        pytest.skip("MongoDB недоступна, запустите docker compose up -d")
    yield client
    client.close()


@pytest.fixture()
def repository(mongo_client):
    repo = MongoRepository(mongo_client["cinema_test"])
    repo.clear()
    for movie in build_seed_movies():
        repo.create(movie)
    repo.ensure_indexes()
    yield repo
    repo.clear()


@pytest.fixture()
def redis_client():
    client = create_redis_client(db=15)
    try:
        client.ping()
    except redis_module.RedisError:
        pytest.skip("Redis недоступен, запустите docker compose up -d")
    client.flushdb()
    yield client
    client.flushdb()
    client.close()


@pytest.fixture()
def cache(redis_client):
    return RedisCache(redis_client, ttl=30, schedule_ttl=30, namespace="test")


@pytest.fixture()
def service(repository, cache):
    return MovieService(repository, cache)