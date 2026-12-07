import pytest

from app import create_app
from repository import MovieRepository
from service import MovieService


@pytest.fixture()
def repository() -> MovieRepository:
    return MovieRepository()


@pytest.fixture()
def service(repository: MovieRepository) -> MovieService:
    return MovieService(repository)


@pytest.fixture()
def app(repository: MovieRepository):
    return create_app(repository)


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def payload() -> dict:
    return {
        "title": "Inception",
        "genre": "sci-fi",
        "director": "Christopher Nolan",
        "year": 2010,
        "duration": 148,
        "rating": 8.8,
    }