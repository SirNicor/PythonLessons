from app.seed import build_seed_movies


def test_redis_connection(redis_client):
    assert redis_client.ping() is True


def test_string_set_get(redis_client):
    redis_client.set("cinema:test:string", "value", ex=30)
    assert redis_client.get("cinema:test:string") == "value"


def test_ttl(redis_client):
    redis_client.set("cinema:test:ttl", "x", ex=45)
    ttl = redis_client.ttl("cinema:test:ttl")
    assert 0 < ttl <= 45


def test_movie_cache_roundtrip(cache):
    movie = build_seed_movies()[0]
    movie.id = "0123456789ab0123456789ab"
    assert cache.set_movie(movie) is True
    loaded = cache.get_movie(movie.id)
    assert loaded.title == movie.title
    assert loaded.sessions[0].start == movie.sessions[0].start


def test_sorted_set_popularity(cache):
    cache.register_view("id1", "Начало")
    cache.register_view("id1", "Начало")
    cache.register_view("id2", "Дюна")
    top = cache.top_popular(2)
    assert top[0]["movie_id"] == "id1"
    assert top[0]["views"] == 2
    assert top[0]["title"] == "Начало"


def test_list_history(cache):
    for index in range(25):
        cache.register_view(f"id{index}", f"Фильм {index}")
    history = cache.recent_history(50)
    assert len(history) == 20


def test_hash_counters(cache):
    cache.incr_counter("hits")
    cache.incr_counter("hits")
    cache.incr_counter("misses")
    counters = cache.counters()
    assert counters["hits"] == 2
    assert counters["misses"] == 1


def test_delete_movie_cache(cache):
    movie = build_seed_movies()[0]
    movie.id = "0123456789ab0123456789ab"
    cache.set_movie(movie)
    cache.delete_movie(movie.id)
    assert cache.get_movie(movie.id) is None


def test_lock(cache):
    assert cache.acquire_lock("resource", ttl=5) is True
    assert cache.acquire_lock("resource", ttl=5) is False
    cache.release_lock("resource")
    assert cache.acquire_lock("resource", ttl=5) is True