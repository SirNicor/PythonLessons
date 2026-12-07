# tests/test_service.py
from decimal import Decimal

import pytest

from errors import ConflictError, NotFoundError, ValidationError
from factories.strategy_factory import StrategyFactory
from factories.ticket_factory import TicketFactory
from models.enums import TicketStatus
from services.booking_service import BookingService


def test_sell_occupies_seat_and_adds_revenue(service, session):
    ticket = service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    assert ticket.price == Decimal("400.00")
    assert not service.session(session.id).is_free(1, 1)
    assert service.revenue() == Decimal("400.00")


def test_same_seat_cannot_be_sold_twice(service, session):
    service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    with pytest.raises(ConflictError):
        service.sell_ticket(session.id, "vip", 1, 1, "Петров")


def test_invalid_place(service, session):
    with pytest.raises(ValidationError):
        service.sell_ticket(session.id, "regular", 99, 1, "Иванов")


def test_student_without_card_rejected(service, session):
    with pytest.raises(ValidationError):
        service.sell_ticket(session.id, "student", 2, 2, "Сидоров")
    assert service.tickets() == []


def test_reserve_confirm_return_cycle(service, session):
    ticket = service.reserve_ticket(session.id, "regular", 3, 3, "Кузнецов")
    assert service.ticket(ticket.id).status is TicketStatus.RESERVED
    assert service.revenue() == 0
    service.confirm_reservation(ticket.id)
    assert service.ticket(ticket.id).status is TicketStatus.SOLD
    assert service.revenue() == Decimal("400.00")
    assert service.return_ticket(ticket.id) == Decimal("400.00")
    assert service.session(session.id).is_free(3, 3)
    assert service.revenue() == 0


def test_vip_refund_is_polymorphic(service, session):
    ticket = service.sell_ticket(session.id, "vip", 2, 2, "Петров")
    assert service.return_ticket(ticket.id) == ticket.price / 2


def test_confirm_only_for_reservation(service, session):
    ticket = service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    with pytest.raises(ConflictError):
        service.confirm_reservation(ticket.id)


def test_return_twice_rejected(service, session):
    ticket = service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    service.return_ticket(ticket.id)
    with pytest.raises(ConflictError):
        service.return_ticket(ticket.id)


def test_service_works_with_any_repository(session):
    class StubRepository:
        def __init__(self):
            self.items = {}
        def add(self, e):
            self.items[e.id] = e
        def get(self, i):
            return self.items.get(i)
        def get_all(self):
            return list(self.items.values())
        def update(self, e):
            self.items[e.id] = e
        def delete(self, i):
            self.items.pop(i, None)

    sessions, tickets = StubRepository(), StubRepository()
    sessions.add(session)
    service = BookingService(sessions, tickets, TicketFactory(), StrategyFactory.create("weekday"))
    ticket = service.sell_ticket(session.id, "regular", 1, 2, "Иванов")
    assert tickets.get(ticket.id).customer == "Иванов"
    assert not sessions.get(session.id).is_free(1, 2)