# interfaces/factory.py
from decimal import Decimal
from typing import Protocol

from models.entities import Ticket
from models.enums import TicketKind, TicketStatus


class TicketCreator(Protocol):
    def create(
        self,
        kind,
        *,
        session_id: str,
        row: int,
        seat: int,
        price: Decimal,
        customer: str,
        student_card: str | None = None,
        status: TicketStatus = TicketStatus.SOLD,
    ) -> Ticket: ...