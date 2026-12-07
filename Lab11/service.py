from typing import List, Optional
from models import Movie, Screening, Ticket
from repository import MovieRepository, ScreeningRepository, TicketRepository
from mongo_cache import MongoCache


class MovieService:
    def __init__(self):
        self.movie_repo = MovieRepository()
        self.screening_repo = ScreeningRepository()
        self.ticket_repo = TicketRepository()
        self.mongo = MongoCache()

    def get_all_movies(self) -> List[Movie]:
        return self.movie_repo.get_all()

    def get_movie(self, movie_id: int) -> Optional[Movie]:
        return self.movie_repo.get_by_id(movie_id)

    def create_movie(self, movie: Movie) -> int:
        if not movie.title:
            raise ValueError('Title is required')
        if movie.duration <= 0:
            raise ValueError('Duration must be positive')
        return self.movie_repo.create(movie)

    def update_movie_full(self, movie: Movie) -> bool:
        if not movie.id:
            raise ValueError('Movie ID is required')
        return self.movie_repo.update_full(movie)

    def update_movie_partial(self, movie_id: int, fields: dict) -> bool:
        return self.movie_repo.update_partial(movie_id, fields)

    def delete_movie(self, movie_id: int) -> bool:
        return self.movie_repo.delete(movie_id)

    def get_top_movies(self, limit: int = 10) -> List[Movie]:
        return self.movie_repo.get_top_rated(limit)

    def get_movies_by_genre(self, genre_name: str) -> List[Movie]:
        return self.movie_repo.get_by_genre(genre_name)

    def get_movie_screenings(self, movie_id: int) -> List[Screening]:
        return self.screening_repo.get_by_movie(movie_id)

    def book_ticket(self, ticket: Ticket) -> int:
        if not ticket.customer_email or '@' not in ticket.customer_email:
            raise ValueError('Invalid email')
        return self.ticket_repo.create_with_transaction(ticket)

    def cancel_ticket(self, ticket_id: int) -> bool:
        return self.ticket_repo.cancel(ticket_id)

    def get_top_movies_cached(self, limit: int = 10) -> List[dict]:
        cached = self.mongo.get_top_movies()
        if cached is not None:
            return cached
        movies = self.get_top_movies(limit)
        self.mongo.set_top_movies(movies)
        return [m.to_dict() for m in movies]

    def invalidate_cache(self):
        self.mongo.invalidate_top_movies()

    def get_recommendations(self, user_id: str) -> Optional[List[dict]]:
        return self.mongo.get_recommendations(user_id)

    def save_recommendations(self, user_id: str, movies: List[Movie]) -> None:
        self.mongo.set_recommendations(user_id, movies)

    def delete_recommendations(self, user_id: str) -> bool:
        return self.mongo.delete_recommendations(user_id)