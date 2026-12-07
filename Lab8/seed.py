# seed.py
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from models.entities import Session
from models.utils import UTC


def _next(weekday, hour):
    delta = (weekday - date.today().weekday()) % 7
    return datetime.combine(date.today() + timedelta(days=delta), time(hour, 0), tzinfo=UTC)


def seed_sessions(sessions):
    if sessions.get_all():
        return
    sessions.add(Session("s1", "Дюна: Часть третья", "A", _next(4, 19), Decimal("400")))
    sessions.add(Session("s2", "Интерстеллар", "A", _next(5, 20), Decimal("550")))
    sessions.add(Session("s3", "Мой сосед Тоторо", "B", _next(6, 12), Decimal("350"),
                         rows=4, seats_per_row=6))