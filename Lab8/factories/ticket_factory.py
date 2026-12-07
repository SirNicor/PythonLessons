# factories/ticket_factory.py
from decimal import Decimal

from factories.ticket_registry import resolve_type
from models.entities import Ticket
from models.enums import TicketKind, TicketStatus, parse_kind
from models.utils import new_id


class TicketFactory:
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
    ) -> Ticket:
        kind = parse_kind(kind)
        ticket_type = resolve_type(kind)
        params = {
            "id": new_id("t-"),
            "session_id": session_id,
            "row": row,
            "seat": seat,
            "price": price,
            "customer": customer,
            "status": status,
        }
        if kind is TicketKind.STUDENT:
            params["student_card"] = student_card or ""
        return ticket_type(**params)