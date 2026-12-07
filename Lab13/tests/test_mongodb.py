import pytest

from app.errors import ValidationError
from app.seed import build_seed_movies


def test_mongodb_connection(mongo_client):
    assert mongo_client.admin.command("ping")["ok"] == 1


def test_create_movie(repository):
    before = repository.count()
    movie = build_seed_movies()[0]
    movie.title = "Тестовый фильм"
    created = repository.create(movie)
    assert created.id is not None
    assert repository.count() == before + 1


def test_get_movie(repository):
    first = repository.list_movies(1)[0]
    loaded = repository.get_by_id(first.id)
    assert loaded.title == first.title
    assert loaded.studio.country == first.studio.country
    assert len(loaded.sessions) == len(first.sessions)


def test_get_missing_movie(repository):
    assert repository.get_by_id("0123456789ab0123456789ab") is None


def test_update_movie(repository):
    first = repository.list_movies(1)[0]
    updated = repository.update(first.id, {"rating": 9.9})
    assert updated.rating == 9.9
    assert repository.get_by_id(first.id).rating == 9.9


def test_delete_movie(repository):
    first = repository.list_movies(1)[0]
    assert repository.delete(first.id) is True
    assert repository.get_by_id(first.id) is None
    assert repository.delete(first.id) is False


def test_filter_by_genre(repository):
    movies = repository.find_by_genre("фантастика")
    assert len(movies) >= 5
    assert all("фантастика" in movie.genres for movie in movies)


def test_filter_by_min_rating(repository):
    movies = repository.find_by_min_rating(8.5)
    assert movies
    assert all(movie.rating >= 8.5 for movie in movies)
    assert movies[0].rating >= movies[-1].rating


def test_embedded_field_filter(repository):
    movies = repository.find_by_studio_country("Россия")
    assert movies
    assert all(movie.studio.country == "Россия" for movie in movies)


def test_sort_and_limit(repository):
    movies = repository.top_rated(3)
    assert len(movies) == 3
    assert movies[0].rating >= movies[1].rating >= movies[2].rating


def test_aggregation_by_genre(repository):
    rows = repository.stats_by_genre()
    assert rows
    total_memberships = sum(len(movie.genres) for movie in repository.list_movies(100))
    assert sum(row["count"] for row in rows) == total_memberships


def test_aggregation_by_status(repository):
    rows = repository.stats_by_status()
    statuses = {row["status"] for row in rows}
    assert {"released", "archived", "upcoming"} <= statuses
    assert sum(row["count"] for row in rows) == repository.count()


def test_invalid_id(repository):
    with pytest.raises(ValidationError):
        repository.get_by_id("not-an-object-id")


def test_invalid_update(repository):
    first = repository.list_movies(1)[0]
    with pytest.raises(ValidationError):
        repository.update(first.id, {"rating": 42})


def test_indexes_created(repository):
    names = repository.index_names()
    assert "genres_1" in names
    assert "status_1_rating_-1" in names
    assert "sessions.start_1" in names