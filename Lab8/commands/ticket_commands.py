# commands/ticket_commands.py
from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

from errors import ConflictError, NotFoundError
from interfaces.repository import Repository
from models.entities import Session, Ticket
from models.enums import TicketStatus
from models.money import ZERO


class _CommandBase:
    def __init__(self, sessions: Repository[Session], tickets: Repository[Ticket]):
        self._sessions = sessions
        self._tickets = tickets

    def _load_session(self, session_id):
        session = self._sessions.get(session_id)
        if session is None:
            raise NotFoundError(f"Сеанс {session_id} не найден")
        return session

    def _load_ticket(self, ticket_id):
        ticket = self._tickets.get(ticket_id)
        if ticket is None:
            raise NotFoundError(f"Билет {ticket_id} не найден")
        return ticket


class IssueTicketCommand(_CommandBase):
    name = "IssueTicket"
    status = TicketStatus.SOLD

    def __init__(self, sessions, tickets, ticket):
        super().__init__(sessions, tickets)
        self._new_ticket = ticket

    def execute(self):
        ticket = self._new_ticket
        session = self._load_session(ticket.session_id)
        if not session.is_free(ticket.row, ticket.seat):
            raise ConflictError(f"Место {ticket.place} уже занято")
        self._tickets.add(replace(ticket, status=self.status))
        self._sessions.update(session.with_seat_taken(ticket.row, ticket.seat))

    def undo(self):
        ticket = self._new_ticket
        self._tickets.delete(ticket.id)
        session = self._load_session(ticket.session_id)
        self._sessions.update(session.with_seat_freed(ticket.row, ticket.seat))


class SellTicketCommand(IssueTicketCommand):
    name = "SellTicket"
    status = TicketStatus.SOLD


class ReserveTicketCommand(IssueTicketCommand):
    name = "ReserveTicket"
    status = TicketStatus.RESERVED


class ConfirmReservationCommand(_CommandBase):
    name = "ConfirmReservation"

    def __init__(self, sessions, tickets, ticket_id):
        super().__init__(sessions, tickets)
        self._ticket_id = ticket_id
        self._before = None

    def execute(self):
        ticket = self._load_ticket(self._ticket_id)
        if ticket.status is not TicketStatus.RESERVED:
            raise ConflictError("Выкупить можно только забронированный билет")
        self._before = ticket
        self._tickets.update(replace(ticket, status=TicketStatus.SOLD))

    def undo(self):
        self._tickets.update(self._before)


class ReturnTicketCommand(_CommandBase):
    name = "ReturnTicket"

    def __init__(self, sessions, tickets, ticket_id):
        super().__init__(sessions, tickets)
        self._ticket_id = ticket_id
        self._before = None
        self._refund = ZERO

    @property
    def refund(self):
        return self._refund

    def execute(self):
        ticket = self._load_ticket(self._ticket_id)
        if ticket.status is TicketStatus.RETURNED:
            raise ConflictError("Билет уже возвращён")
        session = self._load_session(ticket.session_id)
        self._before = ticket
        self._refund = ticket.refund_amount() if ticket.status is TicketStatus.SOLD else ZERO
        self._tickets.update(replace(ticket, status=TicketStatus.RETURNED))
        self._sessions.update(session.with_seat_freed(ticket.row, ticket.seat))

    def undo(self):
        ticket = self._before
        session = self._load_session(ticket.session_id)
        if not session.is_free(ticket.row, ticket.seat):
            raise ConflictError("Отмена возврата невозможна: место уже занято другим билетом")
        self._sessions.update(session.with_seat_taken(ticket.row, ticket.seat))
        self._tickets.update(ticket)