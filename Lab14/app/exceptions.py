class MovieNotFoundError(Exception):
    def __init__(self, movie_id: int):
        self.movie_id = movie_id
        super().__init__(f"Movie with id {movie_id} not found")