# tests/conftest.py
from datetime import timedelta
from decimal import Decimal

import pytest

from factories.strategy_factory import StrategyFactory
from factories.ticket_factory import TicketFactory
from models.entities import Session
from models.utils import utcnow
from repositories.file_repository import FileRepository
from repositories.memory_repository import InMemoryRepository
from repositories.serialization import (
    session_from_dict, session_to_dict, ticket_from_dict, ticket_to_dict,
)
from services.booking_service import BookingService


@pytest.fixture
def session():
    return Session("s1", "Дюна", "A", utcnow() + timedelta(days=1), Decimal("400"))


@pytest.fixture
def factory():
    return TicketFactory()


@pytest.fixture(params=["memory", "file"])
def repos(request, tmp_path):
    if request.param == "memory":
        return InMemoryRepository(), InMemoryRepository()
    return (
        FileRepository(tmp_path / "sessions.json", session_to_dict, session_from_dict),
        FileRepository(tmp_path / "tickets.json", ticket_to_dict, ticket_from_dict),
    )


@pytest.fixture
def service(repos, session):
    sessions, tickets = repos
    sessions.add(session)
    return BookingService(sessions, tickets, TicketFactory(), StrategyFactory.create("weekday"))