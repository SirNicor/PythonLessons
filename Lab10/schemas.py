from typing import Any, Mapping

from exceptions import ValidationError

TEXT_FIELDS = ("title", "genre", "director")
REQUIRED_FIELDS = ("title", "genre", "director", "year", "duration", "rating")
SORTABLE_FIELDS = ("title", "genre", "year", "duration", "rating")


def parse_id(raw: str) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid movie id: {raw}")
    if value <= 0:
        raise ValidationError(f"Invalid movie id: {raw}")
    return value


def _validate_int(value: Any, field: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"Field {field} must be an integer")
    if not minimum <= value <= maximum:
        raise ValidationError(f"Field {field} must be between {minimum} and {maximum}")
    return value


def _validate_rating(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError("Field rating must be a number")
    if not 0 <= value <= 10:
        raise ValidationError("Field rating must be between 0 and 10")
    return float(value)


def validate_payload(data: Any, partial: bool = False) -> dict:
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a JSON object")
    if "id" in data:
        raise ValidationError("Field id is read-only")
    unknown = set(data) - set(REQUIRED_FIELDS)
    if unknown:
        raise ValidationError(f"Unknown fields: {', '.join(sorted(unknown))}")
    if not partial:
        missing = [f for f in REQUIRED_FIELDS if f not in data]
        if missing:
            raise ValidationError(f"Missing fields: {', '.join(missing)}")
    if partial and not data:
        raise ValidationError("Request body must contain at least one field")
    result: dict = {}
    for field in TEXT_FIELDS:
        if field in data:
            value = data[field]
            if not isinstance(value, str) or not value.strip():
                raise ValidationError(f"Field {field} must be a non-empty string")
            result[field] = value.strip()
    if "year" in data:
        result["year"] = _validate_int(data["year"], "year", 1888, 2100)
    if "duration" in data:
        result["duration"] = _validate_int(data["duration"], "duration", 1, 1000)
    if "rating" in data:
        result["rating"] = _validate_rating(data["rating"])
    return result


def parse_query(args: Mapping) -> dict:
    params: dict = {}
    genre = args.get("genre")
    if genre is not None:
        if not genre.strip():
            raise ValidationError("Query parameter genre must not be empty")
        params["genre"] = genre.strip()
    if "year" in args:
        try:
            params["year"] = int(args["year"])
        except ValueError:
            raise ValidationError(f"Invalid year: {args['year']}")
    if "min_rating" in args:
        try:
            params["min_rating"] = float(args["min_rating"])
        except ValueError:
            raise ValidationError(f"Invalid min_rating: {args['min_rating']}")
    sort = args.get("sort")
    if sort is not None:
        if sort not in SORTABLE_FIELDS:
            raise ValidationError(f"Unsupported sort field: {sort}")
        params["sort"] = sort
    order = args.get("order", "asc")
    if order not in ("asc", "desc"):
        raise ValidationError("Query parameter order must be asc or desc")
    params["order"] = order
    return params