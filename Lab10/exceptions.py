class ApiError(Exception):
    status_code: int = 400
    code: str = "BAD_REQUEST"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message

    def to_dict(self) -> dict:
        return {"error": self.message, "code": self.code}


class ValidationError(ApiError):
    status_code = 400
    code = "VALIDATION_ERROR"


class MovieNotFoundError(ApiError):
    status_code = 404
    code = "MOVIE_NOT_FOUND"

    def __init__(self, movie_id: int) -> None:
        super().__init__(f"Movie with id {movie_id} not found")