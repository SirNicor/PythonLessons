# tests/test_factory.py
from decimal import Decimal

import pytest

from errors import ValidationError
from models.entities import RegularTicket, StudentTicket, VipTicket
from models.enums import TicketKind


def _create(factory, kind, **kw):
    params = dict(session_id="s1", row=1, seat=1, price=Decimal("400"), customer="Иванов")
    params.update(kw)
    return factory.create(kind, **params)


def test_factory_creates_concrete_types(factory):
    assert isinstance(_create(factory, "regular"), RegularTicket)
    assert isinstance(_create(factory, TicketKind.VIP), VipTicket)
    assert isinstance(_create(factory, "student", student_card="СТ-1"), StudentTicket)


def test_vip_has_lounge_by_default(factory):
    assert _create(factory, "vip").lounge_access is True


def test_student_ticket_requires_card(factory):
    with pytest.raises(ValidationError):
        _create(factory, "student")
    with pytest.raises(ValidationError):
        _create(factory, "student", student_card="   ")


def test_unknown_kind(factory):
    with pytest.raises(ValidationError):
        _create(factory, "platinum")


def test_ids_are_unique(factory):
    assert _create(factory, "regular").id != _create(factory, "regular").id