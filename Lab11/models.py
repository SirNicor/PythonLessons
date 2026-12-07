from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional

@dataclass
class Movie:
    id: Optional[int]
    title: str
    year: int
    duration: int
    rating: Optional[float]
    description: Optional[str]
    poster_url: Optional[str]

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class Genre:
    id: Optional[int]
    name: str

@dataclass
class Hall:
    id: Optional[int]
    name: str
    capacity: int

@dataclass
class Screening:
    id: Optional[int]
    movie_id: int
    hall_id: int
    start_time: datetime
    price: float

@dataclass
class Ticket:
    id: Optional[int]
    screening_id: int
    seat_number: str
    customer_email: str
    status: str
    created_at: Optional[datetime]