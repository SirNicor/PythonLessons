from dataclasses import asdict, dataclass


@dataclass
class Movie:
    id: int
    title: str
    genre: str
    director: str
    year: int
    duration: int
    rating: float

    def to_dict(self) -> dict:
        return asdict(self)