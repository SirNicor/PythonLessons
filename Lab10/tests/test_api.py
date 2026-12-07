def test_get_list_empty(client) -> None:
    response = client.get("/movies")
    assert response.status_code == 200
    assert response.json == []


def test_create_movie(client, payload: dict) -> None:
    response = client.post("/movies", json=payload)
    assert response.status_code == 201
    assert response.headers["Location"] == "/movies/1"
    assert response.json["id"] == 1
    assert response.json["title"] == "Inception"


def test_get_movie(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    response = client.get("/movies/1")
    assert response.status_code == 200
    assert response.json["director"] == "Christopher Nolan"


def test_get_movie_not_found(client) -> None:
    response = client.get("/movies/999")
    assert response.status_code == 404
    assert response.json["code"] == "MOVIE_NOT_FOUND"
    assert "error" in response.json


def test_get_movie_invalid_id(client) -> None:
    response = client.get("/movies/abc")
    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"


def test_create_invalid_body(client, payload: dict) -> None:
    payload["title"] = ""
    payload["rating"] = -5
    response = client.post("/movies", json=payload)
    assert response.status_code == 400
    assert response.json["code"] == "VALIDATION_ERROR"


def test_create_non_json_body(client) -> None:
    response = client.post("/movies", data="not json", content_type="application/json")
    assert response.status_code == 400


def test_put_movie(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    response = client.put("/movies/1", json={**payload, "title": "Inception (2010)", "rating": 9.0})
    assert response.status_code == 200
    assert response.json["title"] == "Inception (2010)"
    assert response.json["rating"] == 9.0


def test_put_requires_all_fields(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    response = client.put("/movies/1", json={"title": "Only title"})
    assert response.status_code == 400


def test_patch_movie(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    response = client.patch("/movies/1", json={"rating": 9.2})
    assert response.status_code == 200
    assert response.json["rating"] == 9.2
    assert response.json["title"] == "Inception"


def test_delete_movie(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    response = client.delete("/movies/1")
    assert response.status_code == 204
    assert response.data == b""
    assert client.get("/movies/1").status_code == 404


def test_filter_by_genre(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    client.post("/movies", json={**payload, "title": "The Matrix", "genre": "action"})
    response = client.get("/movies?genre=action")
    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["title"] == "The Matrix"


def test_filter_by_min_rating(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    client.post("/movies", json={**payload, "title": "The Room", "rating": 3.6})
    response = client.get("/movies?min_rating=8")
    assert len(response.json) == 1
    assert response.json[0]["rating"] == 8.8


def test_sort_desc(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    client.post("/movies", json={**payload, "title": "The Room", "rating": 3.6})
    response = client.get("/movies?sort=rating&order=desc")
    assert [m["rating"] for m in response.json] == [8.8, 3.6]


def test_sort_invalid_field(client) -> None:
    response = client.get("/movies?sort=password")
    assert response.status_code == 400


def test_by_genre(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    client.post("/movies", json={**payload, "title": "Dune", "year": 2021})
    client.post("/movies", json={**payload, "title": "Heat", "genre": "crime"})
    response = client.get("/movies/by-genre?genre=sci-fi")
    assert response.status_code == 200
    assert {m["title"] for m in response.json} == {"Inception", "Dune"}


def test_by_genre_requires_param(client) -> None:
    response = client.get("/movies/by-genre")
    assert response.status_code == 400


def test_method_not_allowed(client, payload: dict) -> None:
    client.post("/movies", json=payload)
    response = client.post("/movies/1", json=payload)
    assert response.status_code == 405
    assert response.json["code"] == "METHOD_NOT_ALLOWED"