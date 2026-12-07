from threading import Lock

from models import Movie


class MovieRepository:
    def __init__(self) -> None:
        self._items: dict[int, Movie] = {}
        self._next_id: int = 1
        self._lock = Lock()

    def get_all(self) -> list[Movie]:
        with self._lock:
            return list(self._items.values())

    def get_by_id(self, movie_id: int) -> Movie | None:
        with self._lock:
            return self._items.get(movie_id)

    def create(self, movie: Movie) -> Movie:
        with self._lock:
            movie.id = self._next_id
            self._next_id += 1
            self._items[movie.id] = movie
            return movie

    def update(self, movie: Movie) -> Movie:
        with self._lock:
            self._items[movie.id] = movie
            return movie

    def delete(self, movie_id: int) -> bool:
        with self._lock:
            return self._items.pop(movie_id, None) is not None