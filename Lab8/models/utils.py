# models/utils.py
from datetime import datetime, timezone
from uuid import uuid4

UTC = timezone.utc


def utcnow():
    return datetime.now(UTC).replace(microsecond=0)


def as_utc(value):
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def new_id(prefix=""):
    return f"{prefix}{uuid4().hex[:8]}"