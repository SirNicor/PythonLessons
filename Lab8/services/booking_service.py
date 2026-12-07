# services/booking_service.py
from __future__ import annotations

from decimal import Decimal

from commands.invoker import CommandInvoker
from commands.ticket_commands import (
    ConfirmReservationCommand,
    ReserveTicketCommand,
    ReturnTicketCommand,
    SellTicketCommand,
)
from errors import NotFoundError
from interfaces.factory import TicketCreator
from interfaces.pricing import PricingStrategy
from interfaces.repository import Repository
from models.entities import Session, Ticket
from models.enums import TicketKind, TicketStatus, parse_kind
from models.money import ZERO


class BookingService:
    def __init__(
        self,
        sessions: Repository[Session],
        tickets: Repository[Ticket],
        factory: TicketCreator,
        pricing: PricingStrategy,
        invoker: CommandInvoker | None = None,
    ):
        self._sessions = sessions
        self._tickets = tickets
        self._factory = factory
        self._pricing = pricing
        self._invoker = invoker or CommandInvoker()

    @property
    def pricing_name(self):
        return self._pricing.name

    def set_pricing(self, pricing):
        self._pricing = pricing

    def price(self, session_id, kind):
        return self._pricing.calculate(self.session(session_id), parse_kind(kind))

    def add_session(self, session):
        self._sessions.add(session)

    def sessions(self):
        return sorted(self._sessions.get_all(), key=lambda s: s.start)

    def session(self, session_id):
        session = self._sessions.get(session_id)
        if session is None:
            raise NotFoundError(f"Сеанс {session_id} не найден")
        return session

    def hall_map(self, session_id):
        session = self.session(session_id)
        lines = []
        for row in range(1, session.rows + 1):
            cells = ["." if session.is_free(row, seat) else "X"
                     for seat in range(1, session.seats_per_row + 1)]
            lines.append(f"ряд {row}: " + " ".join(cells))
        return lines

    def sell_ticket(self, session_id, kind, row, seat, customer, student_card=None):
        ticket = self._build_ticket(session_id, kind, row, seat, customer, student_card)
        self._invoker.execute(SellTicketCommand(self._sessions, self._tickets, ticket))
        return ticket

    def reserve_ticket(self, session_id, kind, row, seat, customer, student_card=None):
        ticket = self._build_ticket(session_id, kind, row, seat, customer, student_card)
        self._invoker.execute(ReserveTicketCommand(self._sessions, self._tickets, ticket))
        return ticket

    def confirm_reservation(self, ticket_id):
        self._invoker.execute(
            ConfirmReservationCommand(self._sessions, self._tickets, ticket_id)
        )
        return self.ticket(ticket_id)

    def return_ticket(self, ticket_id):
        command = ReturnTicketCommand(self._sessions, self._tickets, ticket_id)
        self._invoker.execute(command)
        return command.refund

    def _build_ticket(self, session_id, kind, row, seat, customer, student_card):
        session = self.session(session_id)
        kind = parse_kind(kind)
        session.check_place(row, seat)
        price = self._pricing.calculate(session, kind)
        return self._factory.create(
            kind, session_id=session_id, row=row, seat=seat,
            price=price, customer=customer, student_card=student_card,
        )

    def ticket(self, ticket_id):
        ticket = self._tickets.get(ticket_id)
        if ticket is None:
            raise NotFoundError(f"Билет {ticket_id} не найден")
        return ticket

    def tickets(self, *, session_id=None, status=None):
        items = self._tickets.get_all()
        if session_id is not None:
            items = [t for t in items if t.session_id == session_id]
        if status is not None:
            items = [t for t in items if t.status is status]
        return sorted(items, key=lambda t: t.created_at)

    def revenue(self, session_id=None):
        return sum(
            (t.price for t in self.tickets(session_id=session_id, status=TicketStatus.SOLD)),
            ZERO,
        )

    def history(self):
        return self._invoker.history()

    def undo(self):
        return self._invoker.undo()