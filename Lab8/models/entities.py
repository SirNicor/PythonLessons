# models/entities.py
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import Decimal
from typing import ClassVar

from errors import ValidationError
from models.enums import TicketKind, TicketStatus
from models.money import money
from models.utils import as_utc, utcnow


@dataclass(slots=True)
class Session:
    id: str
    movie: str
    hall: str
    start: datetime
    base_price: Decimal
    rows: int = 5
    seats_per_row: int = 8
    occupied: frozenset[str] = frozenset()

    def __post_init__(self):
        self.movie = self.movie.strip()
        if not self.movie:
            raise ValidationError("Название фильма не может быть пустым")
        if self.rows < 1 or self.seats_per_row < 1:
            raise ValidationError("Некорректная схема зала")
        self.base_price = money(self.base_price)
        if self.base_price <= 0:
            raise ValidationError("Базовая цена должна быть положительной")
        self.start = as_utc(self.start)
        self.occupied = frozenset(self.occupied)

    @property
    def capacity(self):
        return self.rows * self.seats_per_row

    @staticmethod
    def seat_key(row, seat):
        return f"{row}:{seat}"

    def check_place(self, row, seat):
        if not (1 <= row <= self.rows and 1 <= seat <= self.seats_per_row):
            raise ValidationError(f"Места {row}:{seat} в зале нет")

    def is_free(self, row, seat):
        self.check_place(row, seat)
        return self.seat_key(row, seat) not in self.occupied

    def with_seat_taken(self, row, seat):
        self.check_place(row, seat)
        return replace(self, occupied=self.occupied | {self.seat_key(row, seat)})

    def with_seat_freed(self, row, seat):
        self.check_place(row, seat)
        return replace(self, occupied=self.occupied - {self.seat_key(row, seat)})


@dataclass(slots=True)
class Ticket:
    id: str
    session_id: str
    row: int
    seat: int
    price: Decimal
    customer: str
    status: TicketStatus = TicketStatus.SOLD
    created_at: datetime = field(default_factory=utcnow)

    kind: ClassVar[TicketKind] = TicketKind.REGULAR
    refund_rate: ClassVar[Decimal] = Decimal("1.0")

    def __post_init__(self):
        self.customer = self.customer.strip()
        if not self.customer:
            raise ValidationError("Не указано имя покупателя")
        if self.row < 1 or self.seat < 1:
            raise ValidationError("Ряд и место должны быть положительными")
        self.price = money(self.price)
        if self.price < 0:
            raise ValidationError("Цена не может быть отрицательной")
        self.status = TicketStatus(self.status)
        self.created_at = as_utc(self.created_at)

    @property
    def place(self):
        return f"{self.row}:{self.seat}"

    def refund_amount(self):
        return money(self.price * self.refund_rate)


@dataclass(slots=True)
class RegularTicket(Ticket):
    kind: ClassVar[TicketKind] = TicketKind.REGULAR
    refund_rate: ClassVar[Decimal] = Decimal("1.0")


@dataclass(slots=True)
class VipTicket(Ticket):
    kind: ClassVar[TicketKind] = TicketKind.VIP
    refund_rate: ClassVar[Decimal] = Decimal("0.5")
    lounge_access: bool = True


@dataclass(slots=True)
class StudentTicket(Ticket):
    kind: ClassVar[TicketKind] = TicketKind.STUDENT
    refund_rate: ClassVar[Decimal] = Decimal("1.0")
    student_card: str = ""

    def __post_init__(self):
        Ticket.__post_init__(self)
        self.student_card = self.student_card.strip()
        if not self.student_card:
            raise ValidationError("Студенческий билет требует номер студенческого")