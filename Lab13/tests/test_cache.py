import time

import pytest
import redis as redis_module

from app.cache import RedisCache
from app.errors import NotFoundError
from app.service import MovieService


def test_cache_aside_miss_then_hit(service):
    movie = service.list_movies(1)[0]
    first = service.get_movie(movie.id)
    second = service.get_movie(movie.id)
    assert first["source"] == "mongodb"
    assert second["source"] == "redis"
    assert second["movie"].title == movie.title


def test_ttl_applied(service, cache):
    movie = service.list_movies(1)[0]
    service.get_movie(movie.id)
    ttl = cache.movie_ttl(movie.id)
    assert 0 < ttl <= 30


def test_ttl_expiry(repository, redis_client):
    cache = RedisCache(redis_client, ttl=1, namespace="exp")
    service = MovieService(repository, cache)
    movie = service.list_movies(1)[0]
    assert service.get_movie(movie.id)["source"] == "mongodb"
    assert service.get_movie(movie.id)["source"] == "redis"
    time.sleep(1.2)
    assert service.get_movie(movie.id)["source"] == "mongodb"


def test_invalidation_on_update(service, cache):
    movie = service.list_movies(1)[0]
    service.get_movie(movie.id)
    assert cache.get_movie(movie.id) is not None
    service.update_movie(movie.id, {"rating": 9.5})
    assert cache.get_movie(movie.id) is None
    refreshed = service.get_movie(movie.id)
    assert refreshed["source"] == "mongodb"
    assert refreshed["movie"].rating == 9.5
    assert cache.get_movie(movie.id).rating == 9.5


def test_invalidation_on_delete(service, cache):
    movie = service.list_movies(1)[0]
    service.get_movie(movie.id)
    service.delete_movie(movie.id)
    assert cache.get_movie(movie.id) is None
    with pytest.raises(NotFoundError):
        service.get_movie(movie.id)


def test_schedule_cache(service):
    first = service.upcoming_schedule(72)
    second = service.upcoming_schedule(72)
    assert first["source"] == "mongodb"
    assert second["source"] == "redis"
    assert first["sessions"] == second["sessions"]
    assert len(first["sessions"]) > 0


def test_clear_cache(service, cache):
    movie = service.list_movies(1)[0]
    service.get_movie(movie.id)
    service.upcoming_schedule(24)
    removed = cache.clear_movie_cache()
    assert removed >= 1
    assert service.get_movie(movie.id)["source"] == "mongodb"


def test_missing_movie(service):
    with pytest.raises(NotFoundError):
        service.get_movie("0123456789ab0123456789ab")


def test_corrupted_cache_entry(service, cache, redis_client):
    movie = service.list_movies(1)[0]
    redis_client.set(cache.movie_key(movie.id), "{broken json")
    result = service.get_movie(movie.id)
    assert result["source"] == "mongodb"
    assert cache.get_movie(movie.id) is not None


def test_redis_down_fallback(repository):
    broken = redis_module.Redis(
        host="localhost", port=6399, decode_responses=True,
        socket_connect_timeout=0.3, socket_timeout=0.3,
    )
    cache = RedisCache(broken, ttl=30, namespace="broken")
    service = MovieService(repository, cache)
    movie = service.list_movies(1)[0]
    result = service.get_movie(movie.id)
    assert result["source"] == "mongodb"
    assert result["movie"].id == movie.id


def test_benchmark_small(service):
    report = service.benchmark((10, 20))
    assert len(report["results"]) == 2
    for row in report["results"]:
        assert row["mongo_total"] > 0
        assert row["redis_total"] > 0
        assert row["mongo_avg_ms"] > 0