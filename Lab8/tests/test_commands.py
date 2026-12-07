# tests/test_commands.py
import pytest

from errors import ConflictError, NotFoundError
from models.enums import TicketStatus


def test_history_records_operations(service, session):
    ticket = service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    service.return_ticket(ticket.id)
    assert service.history() == ["SellTicket", "ReturnTicket"]


def test_undo_sell(service, session):
    ticket = service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    assert service.undo() == "SellTicket"
    with pytest.raises(NotFoundError):
        service.ticket(ticket.id)
    assert service.session(session.id).is_free(1, 1)
    assert service.history() == []


def test_undo_reserve(service, session):
    ticket = service.reserve_ticket(session.id, "vip", 2, 2, "Петров")
    service.undo()
    assert service.tickets() == []
    assert service.session(session.id).is_free(2, 2)


def test_undo_confirm(service, session):
    ticket = service.reserve_ticket(session.id, "regular", 3, 3, "Кузнецов")
    service.confirm_reservation(ticket.id)
    service.undo()
    assert service.ticket(ticket.id).status is TicketStatus.RESERVED
    assert not service.session(session.id).is_free(3, 3)     # место остаётся занятым бронью


def test_undo_return(service, session):
    ticket = service.sell_ticket(session.id, "vip", 2, 2, "Петров")
    service.return_ticket(ticket.id)
    service.undo()
    assert service.ticket(ticket.id).status is TicketStatus.SOLD
    assert not service.session(session.id).is_free(2, 2)
    assert service.revenue() == ticket.price

def test_undo_empty_history(service):
    with pytest.raises(ConflictError):
        service.undo()


def test_failed_command_is_not_recorded(service):
    with pytest.raises(NotFoundError):
        service.return_ticket("nope")
    assert service.history() == []