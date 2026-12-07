import pytest

from exceptions import MovieNotFoundError, ValidationError
from service import MovieService


def test_create_and_get(service: MovieService, payload: dict) -> None:
    created = service.create_movie(payload)
    assert created.id == 1
    assert service.get_movie(1).title == "Inception"


def test_get_missing_raises(service: MovieService) -> None:
    with pytest.raises(MovieNotFoundError):
        service.get_movie(999)


def test_create_invalid_payload_raises(service: MovieService, payload: dict) -> None:
    payload["rating"] = -1
    with pytest.raises(ValidationError):
        service.create_movie(payload)


def test_patch_updates_only_given_fields(service: MovieService, payload: dict) -> None:
    service.create_movie(payload)
    updated = service.patch_movie(1, {"rating": 9.1})
    assert updated.rating == 9.1
    assert updated.title == "Inception"
    assert updated.year == 2010


def test_filter_by_genre(service: MovieService, payload: dict) -> None:
    service.create_movie(payload)
    service.create_movie({**payload, "title": "The Matrix", "genre": "action"})
    result = service.get_movies({"genre": "SCI-FI"})
    assert len(result) == 1
    assert result[0].title == "Inception"


def test_sort_by_rating_desc(service: MovieService, payload: dict) -> None:
    service.create_movie(payload)
    service.create_movie({**payload, "title": "The Room", "rating": 3.6})
    result = service.get_movies({"sort": "rating", "order": "desc"})
    assert [m.rating for m in result] == [8.8, 3.6]


def test_delete_missing_raises(service: MovieService) -> None:
    with pytest.raises(MovieNotFoundError):
        service.delete_movie(42)