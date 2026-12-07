import logging

from app.exceptions import MovieNotFoundError
from app.repositories.movie import MovieRepository
from app.schemas.movie import MovieCreate, MovieListResponse, MovieResponse, MovieUpdate, StatisticsResponse

logger = logging.getLogger("movies_api.service")


class MovieService:
    def __init__(self, repository: MovieRepository, cache, cache_ttl: int):
        self.repository = repository
        self.cache = cache
        self.cache_ttl = cache_ttl

    def _cache_key(self, movie_id: int) -> str:
        return f"movie:{movie_id}"

    async def _cache_get(self, key: str) -> str | None:
        try:
            return await self.cache.get(key)
        except Exception:
            logger.warning("Cache read failed for key %s", key)
            return None

    async def _cache_set(self, key: str, value: str) -> None:
        try:
            await self.cache.setex(key, self.cache_ttl, value)
        except Exception:
            logger.warning("Cache write failed for key %s", key)

    async def _cache_delete(self, key: str) -> None:
        try:
            await self.cache.delete(key)
        except Exception:
            logger.warning("Cache delete failed for key %s", key)

    async def _get_existing(self, movie_id: int):
        movie = await self.repository.get_by_id(movie_id)
        if movie is None:
            raise MovieNotFoundError(movie_id)
        return movie

    async def create_movie(self, data: MovieCreate) -> MovieResponse:
        movie = await self.repository.create(data)
        return MovieResponse.model_validate(movie)

    async def get_movie(self, movie_id: int) -> MovieResponse:
        key = self._cache_key(movie_id)
        cached = await self._cache_get(key)
        if cached is not None:
            return MovieResponse.model_validate_json(cached)
        movie = await self._get_existing(movie_id)
        response = MovieResponse.model_validate(movie)
        await self._cache_set(key, response.model_dump_json())
        return response

    async def get_movies(self, skip: int, limit: int, genre: str | None, year: int | None,
                         sort_by: str, order: str) -> MovieListResponse:
        movies, total = await self.repository.get_all(skip, limit, genre, year, sort_by, order)
        return MovieListResponse(
            items=[MovieResponse.model_validate(m) for m in movies],
            total=total, skip=skip, limit=limit,
        )

    async def replace_movie(self, movie_id: int, data: MovieCreate) -> MovieResponse:
        movie = await self._get_existing(movie_id)
        movie = await self.repository.replace(movie, data)
        await self._cache_delete(self._cache_key(movie_id))
        return MovieResponse.model_validate(movie)

    async def update_movie(self, movie_id: int, data: MovieUpdate) -> MovieResponse:
        movie = await self._get_existing(movie_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if changes:
            movie = await self.repository.update(movie, changes)
            await self._cache_delete(self._cache_key(movie_id))
        return MovieResponse.model_validate(movie)

    async def delete_movie(self, movie_id: int) -> None:
        movie = await self._get_existing(movie_id)
        await self.repository.delete(movie)
        await self._cache_delete(self._cache_key(movie_id))

    async def search_movies(self, q: str) -> list[MovieResponse]:
        movies = await self.repository.search(q)
        return [MovieResponse.model_validate(m) for m in movies]

    async def get_statistics(self) -> StatisticsResponse:
        return StatisticsResponse(**await self.repository.get_statistics())