# models/enums.py
from enum import Enum

from errors import ValidationError


class TicketKind(str, Enum):
    REGULAR = "regular"
    VIP = "vip"
    STUDENT = "student"


class TicketStatus(str, Enum):
    RESERVED = "reserved"
    SOLD = "sold"
    RETURNED = "returned"


def parse_kind(value):
    try:
        return TicketKind(value)
    except ValueError:
        raise ValidationError(f"Неизвестный вид билета: {value!r}") from None


def parse_status(value):
    try:
        return TicketStatus(value)
    except ValueError:
        raise ValidationError(f"Неизвестный статус билета: {value!r}") from None