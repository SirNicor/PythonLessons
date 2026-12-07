from dataclasses import replace
from typing import Any

from exceptions import MovieNotFoundError, ValidationError
from models import Movie
from repository import MovieRepository
from schemas import validate_payload


class MovieService:
    def __init__(self, repository: MovieRepository) -> None:
        self.repository = repository

    def get_movies(self, params: dict) -> list[Movie]:
        movies = self.repository.get_all()
        if "genre" in params:
            genre = params["genre"].lower()
            movies = [m for m in movies if m.genre.lower() == genre]
        if "year" in params:
            movies = [m for m in movies if m.year == params["year"]]
        if "min_rating" in params:
            movies = [m for m in movies if m.rating >= params["min_rating"]]
        sort = params.get("sort")
        if sort:
            movies.sort(key=lambda m: getattr(m, sort), reverse=params.get("order") == "desc")
        return movies

    def get_movie(self, movie_id: int) -> Movie:
        movie = self.repository.get_by_id(movie_id)
        if movie is None:
            raise MovieNotFoundError(movie_id)
        return movie

    def create_movie(self, data: Any) -> Movie:
        fields = validate_payload(data)
        return self.repository.create(Movie(id=0, **fields))

    def replace_movie(self, movie_id: int, data: Any) -> Movie:
        current = self.get_movie(movie_id)
        fields = validate_payload(data)
        return self.repository.update(replace(current, **fields))

    def patch_movie(self, movie_id: int, data: Any) -> Movie:
        current = self.get_movie(movie_id)
        fields = validate_payload(data, partial=True)
        return self.repository.update(replace(current, **fields))

    def delete_movie(self, movie_id: int) -> None:
        self.get_movie(movie_id)
        self.repository.delete(movie_id)

    def get_by_genre(self, genre: str | None) -> list[Movie]:
        if genre is None or not genre.strip():
            raise ValidationError("Query parameter genre is required")
        target = genre.strip().lower()
        return [m for m in self.repository.get_all() if m.genre.lower() == target]