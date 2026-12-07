import time
from datetime import datetime, timedelta

from app.errors import NotFoundError, StorageError, ValidationError
from app.models import Movie, parse_int


class MovieService:
    def __init__(self, repository, cache):
        self.repository = repository
        self.cache = cache

    def add_movie(self, data):
        movie = Movie.from_input(data)
        movie = self.repository.create(movie)
        self.cache.clear_schedule()
        self.cache.publish_event("movie.created", {"movie_id": movie.id, "title": movie.title})
        return movie

    def get_movie(self, movie_id):
        cached = self.cache.get_movie(movie_id)
        if cached is not None:
            self.cache.incr_counter("hits")
            self.cache.register_view(movie_id, cached.title)
            return {"movie": cached, "source": "redis"}
        self.cache.incr_counter("misses")
        movie = self._load_with_lock(movie_id)
        if movie is None:
            raise NotFoundError(f"Фильм {movie_id} не найден")
        self.cache.register_view(movie.id, movie.title)
        return {"movie": movie, "source": "mongodb"}

    def _load_with_lock(self, movie_id):
        lock_name = f"movie:{movie_id}"
        if self.cache.acquire_lock(lock_name):
            try:
                movie = self.repository.get_by_id(movie_id)
                if movie is not None:
                    self.cache.set_movie(movie)
                return movie
            finally:
                self.cache.release_lock(lock_name)
        for _ in range(20):
            time.sleep(0.05)
            cached = self.cache.get_movie(movie_id)
            if cached is not None:
                return cached
        return self.repository.get_by_id(movie_id)

    def list_movies(self, limit=50):
        return self.repository.list_movies(parse_int(limit, "limit", 1, 500))

    def search(self, criterion, value):
        handlers = {
            "genre": self.repository.find_by_genre,
            "status": self.repository.find_by_status,
            "min_rating": self.repository.find_by_min_rating,
            "director": self.repository.find_by_director,
            "country": self.repository.find_by_studio_country,
            "hall": self.repository.find_by_hall,
        }
        if criterion not in handlers:
            raise ValidationError(f"Неизвестный критерий: {criterion}")
        return handlers[criterion](value)

    def top_rated(self, limit=5):
        return self.repository.top_rated(limit)

    def longest_movies(self, limit=5):
        return self.repository.longest_movies(limit)

    def update_movie(self, movie_id, changes):
        movie = self.repository.update(movie_id, changes)
        if movie is None:
            raise NotFoundError(f"Фильм {movie_id} не найден")
        self.invalidate(movie)
        self.cache.publish_event("movie.updated", {"movie_id": movie.id, "title": movie.title})
        return movie

    def delete_movie(self, movie_id):
        movie = self.repository.get_by_id(movie_id)
        if movie is None:
            raise NotFoundError(f"Фильм {movie_id} не найден")
        deleted = self.repository.delete(movie_id)
        if deleted:
            self.invalidate(movie)
            self.cache.remove_from_popular(movie_id)
            self.cache.publish_event("movie.deleted", {"movie_id": movie_id, "title": movie.title})
        return deleted

    def invalidate(self, movie):
        self.cache.delete_movie(movie.id)
        self.cache.clear_schedule()
        self.cache.update_title(movie.id, movie.title)

    def statistics(self):
        return {
            "total": self.repository.count(),
            "by_genre": self.repository.stats_by_genre(),
            "by_status": self.repository.stats_by_status(),
            "top_session_counts": self.repository.top_by_session_count(5),
            "hall_load": self.repository.hall_load(),
            "popular": self.cache.top_popular(5),
        }

    def upcoming_schedule(self, hours=24):
        hours = parse_int(hours, "hours", 1, 168)
        cached = self.cache.get_schedule(hours)
        if cached is not None:
            return {"source": "redis", "sessions": cached}
        now = datetime.now()
        rows = self.repository.upcoming_sessions(now, now + timedelta(hours=hours), limit=50)
        for row in rows:
            row["start"] = row["start"].isoformat(timespec="minutes")
        self.cache.set_schedule(rows, hours)
        return {"source": "mongodb", "sessions": rows}

    def cache_status(self):
        return {"mongodb_documents": self.repository.count(), "redis": self.cache.status()}

    def clear_cache(self):
        return self.cache.clear_movie_cache()

    def benchmark(self, sizes=(100, 1000, 10000), movie_id=None):
        if not sizes:
            raise ValidationError("Пустой список размеров серий")
        for size in sizes:
            parse_int(size, "requests", 1, 100000)
        if movie_id is None:
            movies = self.repository.list_movies(limit=1)
            if not movies:
                raise ValidationError("База пуста, сначала добавьте фильмы")
            movie_id = movies[0].id
        movie = self.repository.get_by_id(movie_id)
        if movie is None:
            raise NotFoundError(f"Фильм {movie_id} не найден")
        self.cache.set_movie(movie)
        if self.cache.get_movie(movie_id) is None:
            raise StorageError("Redis недоступен, бенчмарк невозможен")
        results = []
        for size in sizes:
            mongo_seconds = self._time_loop(lambda: self.repository.get_by_id(movie_id), size)
            redis_seconds = self._time_loop(lambda: self.cache.get_movie(movie_id), size)
            results.append({
                "requests": size,
                "mongo_total": round(mongo_seconds, 4),
                "mongo_avg_ms": round(mongo_seconds / size * 1000, 4),
                "redis_total": round(redis_seconds, 4),
                "redis_avg_ms": round(redis_seconds / size * 1000, 4),
                "speedup": round(mongo_seconds / redis_seconds, 2) if redis_seconds > 0 else None,
            })
        return {"movie_id": movie_id, "title": movie.title, "results": results}

    def cache_demo(self, movie_id):
        steps = []
        self.cache.delete_movie(movie_id)
        first = self.get_movie(movie_id)
        steps.append(("1. Первый запрос (miss, загружен из MongoDB и закэширован)", first["source"], self.cache.movie_ttl(movie_id)))
        second = self.get_movie(movie_id)
        steps.append(("2. Повторный запрос (hit)", second["source"], self.cache.movie_ttl(movie_id)))
        old_rating = second["movie"].rating
        new_rating = round(old_rating + 0.1, 1) if old_rating < 10 else round(old_rating - 0.1, 1)
        self.update_movie(movie_id, {"rating": new_rating})
        steps.append(("3. UPDATE в MongoDB + DELETE кэша", "mongodb", self.cache.movie_ttl(movie_id)))
        third = self.get_movie(movie_id)
        steps.append(("4. Запрос после инвалидации (miss, свежие данные)", third["source"], self.cache.movie_ttl(movie_id)))
        fourth = self.get_movie(movie_id)
        steps.append(("5. Повторный запрос (hit, обновлённый кэш)", fourth["source"], self.cache.movie_ttl(movie_id)))
        return {"movie_id": movie_id, "old_rating": old_rating, "new_rating": new_rating, "steps": steps}

    def index_demo(self, genre="фантастика"):
        query = {"genres": genre}
        if "genres_1" not in self.repository.index_names():
            self.repository.ensure_indexes()
        with_index = self.repository.explain(query)
        self.repository.drop_index("genres_1")
        try:
            without_index = self.repository.explain(query)
        finally:
            self.repository.ensure_indexes()
        return {"genre": genre, "with_index": with_index, "without_index": without_index}

    @staticmethod
    def _time_loop(operation, count):
        start = time.perf_counter()
        for _ in range(count):
            operation()
        return time.perf_counter() - start