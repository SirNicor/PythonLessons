# repositories/serialization.py
from datetime import datetime
from decimal import Decimal

from factories.ticket_registry import resolve_type
from models.entities import Session, Ticket
from models.enums import TicketKind, TicketStatus, parse_kind
from models.money import money

_EXTRA_FIELDS = {
    TicketKind.VIP: ("lounge_access",),
    TicketKind.STUDENT: ("student_card",),
}


def session_to_dict(session):
    return {
        "id": session.id,
        "movie": session.movie,
        "hall": session.hall,
        "start": session.start.isoformat(),
        "base_price": str(session.base_price),
        "rows": session.rows,
        "seats_per_row": session.seats_per_row,
        "occupied": sorted(session.occupied),
    }


def session_from_dict(data):
    return Session(
        id=data["id"],
        movie=data["movie"],
        hall=data["hall"],
        start=datetime.fromisoformat(data["start"]),
        base_price=Decimal(data["base_price"]),
        rows=data["rows"],
        seats_per_row=data["seats_per_row"],
        occupied=frozenset(data["occupied"]),
    )


def ticket_to_dict(ticket):
    data = {
        "kind": ticket.kind.value,
        "id": ticket.id,
        "session_id": ticket.session_id,
        "row": ticket.row,
        "seat": ticket.seat,
        "price": str(ticket.price),
        "customer": ticket.customer,
        "status": ticket.status.value,
        "created_at": ticket.created_at.isoformat(),
    }
    for name in _EXTRA_FIELDS.get(ticket.kind, ()):
        data[name] = getattr(ticket, name)
    return data


def ticket_from_dict(data):
    kind = parse_kind(data["kind"])
    params = {
        "id": data["id"],
        "session_id": data["session_id"],
        "row": data["row"],
        "seat": data["seat"],
        "price": money(data["price"]),
        "customer": data["customer"],
        "status": TicketStatus(data["status"]),
        "created_at": datetime.fromisoformat(data["created_at"]),
    }
    for name in _EXTRA_FIELDS.get(kind, ()):
        if name in data:
            params[name] = data[name]
    return resolve_type(kind)(**params)