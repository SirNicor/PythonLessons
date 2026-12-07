from typing import Literal

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import get_cache
from app.config import settings
from app.database import get_db
from app.repositories.movie import MovieRepository
from app.schemas.movie import MovieCreate, MovieListResponse, MovieResponse, MovieUpdate, StatisticsResponse
from app.services.movie import MovieService

router = APIRouter(prefix="/movies", tags=["Movies"])

NOT_FOUND_RESPONSE = {404: {"description": "Фильм не найден"}}
VALIDATION_RESPONSE = {422: {"description": "Ошибка валидации"}}


def get_movie_service(session: AsyncSession = Depends(get_db), cache=Depends(get_cache)) -> MovieService:
    return MovieService(MovieRepository(session), cache, settings.CACHE_TTL)


@router.post("", response_model=MovieResponse, status_code=status.HTTP_201_CREATED,
             summary="Создать фильм", responses=VALIDATION_RESPONSE)
async def create_movie(data: MovieCreate, service: MovieService = Depends(get_movie_service)):
    return await service.create_movie(data)


@router.get("", response_model=MovieListResponse, summary="Список фильмов",
            description="Фильтрация по жанру и году, сортировка, пагинация.", responses=VALIDATION_RESPONSE)
async def get_movies(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    genre: str | None = Query(None),
    year: int | None = Query(None, ge=1888, le=2100),
    sort_by: Literal["id", "title", "year", "duration", "rating"] = Query("id"),
    order: Literal["asc", "desc"] = Query("asc"),
    service: MovieService = Depends(get_movie_service),
):
    return await service.get_movies(skip, limit, genre, year, sort_by, order)


@router.get("/search", response_model=list[MovieResponse], summary="Поиск фильмов",
            description="Поиск по подстроке в названии или имени режиссёра.", responses=VALIDATION_RESPONSE)
async def search_movies(q: str = Query(..., min_length=1), service: MovieService = Depends(get_movie_service)):
    return await service.search_movies(q)


@router.get("/statistics", response_model=StatisticsResponse, summary="Статистика по фильмам",
            description="Количество фильмов, средний рейтинг, распределение по жанрам.")
async def get_statistics(service: MovieService = Depends(get_movie_service)):
    return await service.get_statistics()


@router.get("/{movie_id}", response_model=MovieResponse, summary="Получить фильм по ID",
            description="Результат кэшируется в Redis (Cache-Aside, TTL).", responses=NOT_FOUND_RESPONSE)
async def get_movie(movie_id: int = Path(..., gt=0), service: MovieService = Depends(get_movie_service)):
    return await service.get_movie(movie_id)


@router.put("/{movie_id}", response_model=MovieResponse, summary="Полностью заменить фильм",
            responses={**NOT_FOUND_RESPONSE, **VALIDATION_RESPONSE})
async def replace_movie(data: MovieCreate, movie_id: int = Path(..., gt=0),
                        service: MovieService = Depends(get_movie_service)):
    return await service.replace_movie(movie_id, data)


@router.patch("/{movie_id}", response_model=MovieResponse, summary="Частично обновить фильм",
            responses={**NOT_FOUND_RESPONSE, **VALIDATION_RESPONSE})
async def update_movie(data: MovieUpdate, movie_id: int = Path(..., gt=0),
                       service: MovieService = Depends(get_movie_service)):
    return await service.update_movie(movie_id, data)


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить фильм",
               responses=NOT_FOUND_RESPONSE)
async def delete_movie(movie_id: int = Path(..., gt=0), service: MovieService = Depends(get_movie_service)):
    await service.delete_movie(movie_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)