async def create_movie(client, data):
    response = await client.post("/movies", json=data)
    assert response.status_code == 201
    return response.json()


async def test_get_empty_list(client):
    response = await client.get("/movies")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0


async def test_create_movie(client, movie_data):
    response = await client.post("/movies", json=movie_data)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    for key, value in movie_data.items():
        assert body[key] == value


async def test_create_movie_missing_fields(client):
    response = await client.post("/movies", json={"title": "Only Title"})
    assert response.status_code == 422


async def test_create_movie_rating_out_of_range(client, movie_data):
    movie_data["rating"] = 11.0
    response = await client.post("/movies", json=movie_data)
    assert response.status_code == 422


async def test_create_movie_invalid_age_rating(client, movie_data):
    movie_data["age_rating"] = "21+"
    response = await client.post("/movies", json=movie_data)
    assert response.status_code == 422


async def test_get_existing_movie(client, movie_data):
    created = await create_movie(client, movie_data)
    response = await client.get(f"/movies/{created['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == movie_data["title"]


async def test_get_missing_movie(client):
    response = await client.get("/movies/99999")
    assert response.status_code == 404


async def test_get_movie_invalid_id(client):
    response = await client.get("/movies/abc")
    assert response.status_code == 422


async def test_put_full_replace(client, movie_data, second_movie_data):
    created = await create_movie(client, movie_data)
    response = await client.put(f"/movies/{created['id']}", json=second_movie_data)
    assert response.status_code == 200
    body = response.json()
    for key, value in second_movie_data.items():
        assert body[key] == value


async def test_put_requires_all_fields(client, movie_data):
    created = await create_movie(client, movie_data)
    response = await client.put(f"/movies/{created['id']}", json={"rating": 9.0})
    assert response.status_code == 422


async def test_put_missing_movie(client, movie_data):
    response = await client.put("/movies/99999", json=movie_data)
    assert response.status_code == 404


async def test_patch_partial_update(client, movie_data):
    created = await create_movie(client, movie_data)
    response = await client.patch(f"/movies/{created['id']}", json={"rating": 9.5})
    assert response.status_code == 200
    body = response.json()
    assert body["rating"] == 9.5
    assert body["title"] == movie_data["title"]
    assert body["duration"] == movie_data["duration"]


async def test_patch_missing_movie(client):
    response = await client.patch("/movies/99999", json={"rating": 9.0})
    assert response.status_code == 404


async def test_delete_movie(client, movie_data):
    created = await create_movie(client, movie_data)
    response = await client.delete(f"/movies/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""
    response = await client.get(f"/movies/{created['id']}")
    assert response.status_code == 404


async def test_delete_twice(client, movie_data):
    created = await create_movie(client, movie_data)
    first = await client.delete(f"/movies/{created['id']}")
    assert first.status_code == 204
    second = await client.delete(f"/movies/{created['id']}")
    assert second.status_code == 404


async def test_filter_by_genre(client, movie_data, second_movie_data, third_movie_data):
    await create_movie(client, movie_data)
    await create_movie(client, second_movie_data)
    await create_movie(client, third_movie_data)
    response = await client.get("/movies", params={"genre": "comedy"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["genre"] == "Comedy"


async def test_filter_by_year(client, movie_data, second_movie_data, third_movie_data):
    await create_movie(client, movie_data)
    await create_movie(client, second_movie_data)
    await create_movie(client, third_movie_data)
    response = await client.get("/movies", params={"year": 2014})
    assert response.status_code == 200
    assert response.json()["total"] == 2


async def test_sort_by_rating_asc_desc(client, movie_data, second_movie_data, third_movie_data):
    await create_movie(client, movie_data)
    await create_movie(client, second_movie_data)
    await create_movie(client, third_movie_data)
    desc = await client.get("/movies", params={"sort_by": "rating", "order": "desc"})
    assert [m["rating"] for m in desc.json()["items"]] == [8.8, 8.6, 8.1]
    asc = await client.get("/movies", params={"sort_by": "rating", "order": "asc"})
    assert [m["rating"] for m in asc.json()["items"]] == [8.1, 8.6, 8.8]


async def test_pagination(client, movie_data, second_movie_data, third_movie_data):
    await create_movie(client, movie_data)
    await create_movie(client, second_movie_data)
    await create_movie(client, third_movie_data)
    response = await client.get("/movies", params={"skip": 1, "limit": 1})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 1
    assert body["items"][0]["title"] == "Interstellar"


async def test_search_by_title(client, movie_data, second_movie_data):
    await create_movie(client, movie_data)
    await create_movie(client, second_movie_data)
    response = await client.get("/movies/search", params={"q": "interstellar"})
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 1
    assert items[0]["title"] == "Interstellar"


async def test_search_by_director(client, movie_data, second_movie_data, third_movie_data):
    await create_movie(client, movie_data)
    await create_movie(client, second_movie_data)
    await create_movie(client, third_movie_data)
    response = await client.get("/movies/search", params={"q": "nolan"})
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_search_no_results(client, movie_data):
    await create_movie(client, movie_data)
    response = await client.get("/movies/search", params={"q": "nonexistent"})
    assert response.status_code == 200
    assert response.json() == []


async def test_statistics(client, movie_data, second_movie_data, third_movie_data):
    await create_movie(client, movie_data)
    await create_movie(client, second_movie_data)
    await create_movie(client, third_movie_data)
    response = await client.get("/movies/statistics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_movies"] == 3
    assert body["average_rating"] == 8.5
    assert body["genre_distribution"] == {"Sci-Fi": 2, "Comedy": 1}


async def test_statistics_empty(client):
    response = await client.get("/movies/statistics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_movies"] == 0
    assert body["average_rating"] == 0.0
    assert body["genre_distribution"] == {}


async def test_invalid_sort_parameter(client):
    response = await client.get("/movies", params={"sort_by": "unknown"})
    assert response.status_code == 422


async def test_invalid_limit_parameter(client):
    response = await client.get("/movies", params={"limit": 0})
    assert response.status_code == 422


async def test_cache_miss_then_hit(client, cache, movie_data):
    created = await create_movie(client, movie_data)
    key = f"movie:{created['id']}"
    assert key not in cache.store
    first = await client.get(f"/movies/{created['id']}")
    assert first.status_code == 200
    assert cache.misses == 1
    assert key in cache.store
    second = await client.get(f"/movies/{created['id']}")
    assert second.status_code == 200
    assert cache.hits == 1
    assert second.json() == first.json()


async def test_cache_invalidation_on_patch(client, cache, movie_data):
    created = await create_movie(client, movie_data)
    key = f"movie:{created['id']}"
    await client.get(f"/movies/{created['id']}")
    assert key in cache.store
    await client.patch(f"/movies/{created['id']}", json={"rating": 9.9})
    assert key not in cache.store
    refreshed = await client.get(f"/movies/{created['id']}")
    assert refreshed.json()["rating"] == 9.9


async def test_cache_invalidation_on_put(client, cache, movie_data, second_movie_data):
    created = await create_movie(client, movie_data)
    key = f"movie:{created['id']}"
    await client.get(f"/movies/{created['id']}")
    assert key in cache.store
    await client.put(f"/movies/{created['id']}", json=second_movie_data)
    assert key not in cache.store


async def test_cache_invalidation_on_delete(client, cache, movie_data):
    created = await create_movie(client, movie_data)
    key = f"movie:{created['id']}"
    await client.get(f"/movies/{created['id']}")
    assert key in cache.store
    await client.delete(f"/movies/{created['id']}")
    assert key not in cache.store