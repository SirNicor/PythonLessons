from models import Movie
from repository import MovieRepository


def make_movie(movie_id: int = 0) -> Movie:
    return Movie(id=movie_id, title="Inception", genre="sci-fi", director="Christopher Nolan", year=2010, duration=148, rating=8.8)


def test_create_assigns_id_and_stores(repository: MovieRepository) -> None:
    first = repository.create(make_movie())
    second = repository.create(make_movie())
    assert first.id == 1
    assert second.id == 2
    assert repository.get_by_id(1) is first
    assert len(repository.get_all()) == 2


def test_update_replaces_existing(repository: MovieRepository) -> None:
    movie = repository.create(make_movie())
    movie.rating = 9.5
    repository.update(movie)
    assert repository.get_by_id(movie.id).rating == 9.5


def test_delete_removes_and_returns_flag(repository: MovieRepository) -> None:
    movie = repository.create(make_movie())
    assert repository.delete(movie.id) is True
    assert repository.get_by_id(movie.id) is None
    assert repository.delete(movie.id) is False