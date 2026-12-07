from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AgeRating = Literal["0+", "6+", "12+", "16+", "18+"]


class MovieCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    director: str = Field(min_length=1, max_length=200)
    genre: str = Field(min_length=1, max_length=100)
    year: int = Field(ge=1888, le=2100)
    duration: int = Field(gt=0, le=1000)
    rating: float = Field(ge=0.0, le=10.0)
    age_rating: AgeRating


class MovieUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    director: str | None = Field(default=None, min_length=1, max_length=200)
    genre: str | None = Field(default=None, min_length=1, max_length=100)
    year: int | None = Field(default=None, ge=1888, le=2100)
    duration: int | None = Field(default=None, gt=0, le=1000)
    rating: float | None = Field(default=None, ge=0.0, le=10.0)
    age_rating: AgeRating | None = None


class MovieResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    director: str
    genre: str
    year: int
    duration: int
    rating: float
    age_rating: str


class MovieListResponse(BaseModel):
    items: list[MovieResponse]
    total: int
    skip: int
    limit: int


class StatisticsResponse(BaseModel):
    total_movies: int
    average_rating: float
    genre_distribution: dict[str, int]