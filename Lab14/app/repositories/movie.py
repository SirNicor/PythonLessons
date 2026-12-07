from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.movie import Movie
from app.schemas.movie import MovieCreate

SORT_COLUMNS = {
    "id": Movie.id,
    "title": Movie.title,
    "year": Movie.year,
    "duration": Movie.duration,
    "rating": Movie.rating,
}


class MovieRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: MovieCreate) -> Movie:
        movie = Movie(**data.model_dump())
        self.session.add(movie)
        await self.session.commit()
        await self.session.refresh(movie)
        return movie

    async def get_by_id(self, movie_id: int) -> Movie | None:
        result = await self.session.execute(select(Movie).where(Movie.id == movie_id))
        return result.scalar_one_or_none()

    async def get_all(self, skip: int, limit: int, genre: str | None, year: int | None,
                      sort_by: str, order: str) -> tuple[list[Movie], int]:
        query = select(Movie)
        count_query = select(func.count(Movie.id))
        if genre:
            query = query.where(func.lower(Movie.genre) == genre.lower())
            count_query = count_query.where(func.lower(Movie.genre) == genre.lower())
        if year is not None:
            query = query.where(Movie.year == year)
            count_query = count_query.where(Movie.year == year)
        total = (await self.session.execute(count_query)).scalar_one()
        column = SORT_COLUMNS[sort_by]
        ordering = column.desc() if order == "desc" else column.asc()
        query = query.order_by(ordering, Movie.id.asc()).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all()), total

    async def replace(self, movie: Movie, data: MovieCreate) -> Movie:
        for key, value in data.model_dump().items():
            setattr(movie, key, value)
        await self.session.commit()
        await self.session.refresh(movie)
        return movie

    async def update(self, movie: Movie, data: dict) -> Movie:
        for key, value in data.items():
            setattr(movie, key, value)
        await self.session.commit()
        await self.session.refresh(movie)
        return movie

    async def delete(self, movie: Movie) -> None:
        await self.session.delete(movie)
        await self.session.commit()

    async def search(self, q: str) -> list[Movie]:
        pattern = f"%{q}%"
        query = select(Movie).where(Movie.title.ilike(pattern) | Movie.director.ilike(pattern)).order_by(Movie.id.asc())
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_statistics(self) -> dict:
        total = (await self.session.execute(select(func.count(Movie.id)))).scalar_one()
        average = (await self.session.execute(select(func.avg(Movie.rating)))).scalar_one()
        genre_rows = await self.session.execute(select(Movie.genre, func.count(Movie.id)).group_by(Movie.genre))
        distribution = {genre: count for genre, count in genre_rows.all()}
        return {
            "total_movies": total,
            "average_rating": round(float(average), 2) if average is not None else 0.0,
            "genre_distribution": distribution,
        }