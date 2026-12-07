from dataclasses import dataclass
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId

from app.errors import ValidationError

STATUSES = ("released", "upcoming", "archived")
REQUIRED_FIELDS = ("title", "director", "genres", "actors", "duration_min", "rating", "status", "studio")
UPDATABLE_FIELDS = REQUIRED_FIELDS + ("sessions",)


def parse_object_id(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise ValidationError(f"Некорректный идентификатор: {value}")


def parse_int(value, name, low, high):
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Поле {name} должно быть целым числом")
    if not low <= result <= high:
        raise ValidationError(f"Поле {name} должно быть в диапазоне {low}..{high}")
    return result


def parse_float(value, name, low, high):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Поле {name} должно быть числом")
    if not low <= result <= high:
        raise ValidationError(f"Поле {name} должно быть в диапазоне {low}..{high}")
    return result


def parse_datetime(value):
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        raise ValidationError(f"Некорректная дата: {value}")


def parse_str_list(value, name):
    if isinstance(value, str):
        items = [item.strip() for item in value.split(",")]
    elif isinstance(value, (list, tuple)):
        items = [str(item).strip() for item in value]
    else:
        raise ValidationError(f"Поле {name} должно быть списком или строкой через запятую")
    items = [item for item in items if item]
    if not items:
        raise ValidationError(f"Поле {name} не может быть пустым")
    return items


@dataclass
class Studio:
    name: str
    country: str

    def to_dict(self):
        return {"name": self.name, "country": self.country}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValidationError("Поле studio должно быть объектом")
        name = str(data.get("name", "")).strip()
        country = str(data.get("country", "")).strip()
        if not name or not country:
            raise ValidationError("studio.name и studio.country обязательны")
        return cls(name=name, country=country)


@dataclass
class Session:
    hall: str
    start: datetime
    price: float
    seats: int

    def to_dict(self):
        return {"hall": self.hall, "start": self.start, "price": self.price, "seats": self.seats}

    def to_json_dict(self):
        return {"hall": self.hall, "start": self.start.isoformat(), "price": self.price, "seats": self.seats}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValidationError("Сеанс должен быть объектом")
        hall = str(data.get("hall", "")).strip()
        if not hall:
            raise ValidationError("Поле hall не может быть пустым")
        return cls(
            hall=hall,
            start=parse_datetime(data.get("start")),
            price=parse_float(data.get("price"), "price", 0.0, 100000.0),
            seats=parse_int(data.get("seats"), "seats", 0, 1000),
        )


def validate_field(name, value):
    if name in ("title", "director"):
        text = str(value).strip()
        if not text:
            raise ValidationError(f"Поле {name} не может быть пустым")
        return text
    if name in ("genres", "actors"):
        return parse_str_list(value, name)
    if name == "duration_min":
        return parse_int(value, name, 1, 1000)
    if name == "rating":
        return parse_float(value, name, 0.0, 10.0)
    if name == "status":
        text = str(value).strip().lower()
        if text not in STATUSES:
            raise ValidationError(f"Статус должен быть одним из: {', '.join(STATUSES)}")
        return text
    if name == "studio":
        return Studio.from_dict(value).to_dict()
    if name == "sessions":
        if not isinstance(value, list):
            raise ValidationError("sessions должен быть массивом")
        return [Session.from_dict(item).to_dict() for item in value]
    raise ValidationError(f"Неизвестное поле: {name}")


def validate_changes(changes):
    if not isinstance(changes, dict) or not changes:
        raise ValidationError("Нет полей для обновления")
    result = {}
    for key, value in changes.items():
        if key not in UPDATABLE_FIELDS:
            raise ValidationError(f"Поле {key} нельзя обновлять")
        result[key] = validate_field(key, value)
    return result


@dataclass
class Movie:
    title: str
    director: str
    genres: list
    actors: list
    duration_min: int
    rating: float
    status: str
    studio: Studio
    sessions: list
    id: str | None = None

    @classmethod
    def from_input(cls, data):
        if not isinstance(data, dict):
            raise ValidationError("Данные фильма должны быть объектом")
        values = {}
        for name in REQUIRED_FIELDS:
            if name not in data:
                raise ValidationError(f"Отсутствует обязательное поле: {name}")
            values[name] = validate_field(name, data[name])
        sessions = [Session.from_dict(item) for item in validate_field("sessions", data.get("sessions", []))]
        studio = Studio.from_dict(values.pop("studio"))
        return cls(studio=studio, sessions=sessions, **values)

    @classmethod
    def from_document(cls, doc):
        return cls(
            id=str(doc["_id"]),
            title=doc["title"],
            director=doc["director"],
            genres=list(doc["genres"]),
            actors=list(doc["actors"]),
            duration_min=doc["duration_min"],
            rating=doc["rating"],
            status=doc["status"],
            studio=Studio.from_dict(doc["studio"]),
            sessions=[Session.from_dict(item) for item in doc.get("sessions", [])],
        )

    @classmethod
    def from_json_dict(cls, data):
        movie = cls.from_input(data)
        movie.id = data.get("id")
        return movie

    def to_document(self):
        return {
            "title": self.title,
            "director": self.director,
            "genres": self.genres,
            "actors": self.actors,
            "duration_min": self.duration_min,
            "rating": self.rating,
            "status": self.status,
            "studio": self.studio.to_dict(),
            "sessions": [session.to_dict() for session in self.sessions],
        }

    def to_json_dict(self):
        payload = self.to_document()
        payload["id"] = self.id
        payload["sessions"] = [session.to_json_dict() for session in self.sessions]
        return payload