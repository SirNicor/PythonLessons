# tests/test_strategy.py
from datetime import datetime
from decimal import Decimal

import pytest

from errors import ValidationError
from factories.strategy_factory import StrategyFactory
from models.enums import TicketKind
from models.utils import UTC
from strategies.special import SpecialPricing
from strategies.weekday import WeekdayPricing
from strategies.weekend import WeekendPricing


def test_three_strategies_give_three_prices(session):
    prices = [s().calculate(session, TicketKind.REGULAR)
              for s in (WeekdayPricing, WeekendPricing, SpecialPricing)]
    assert prices == [Decimal("400.00"), Decimal("520.00"), Decimal("240.00")]
    assert len(set(prices)) == 3


def test_student_is_cheaper_than_regular(session):
    for strategy in (WeekdayPricing(), WeekendPricing(), SpecialPricing()):
        assert strategy.calculate(session, TicketKind.STUDENT) < \
               strategy.calculate(session, TicketKind.REGULAR)


def test_switching_strategy_does_not_change_service(service, session):
    before = service.price(session.id, "regular")
    service.set_pricing(StrategyFactory.create("weekend"))
    after = service.price(session.id, "regular")
    assert before != after
    assert service.pricing_name == "weekend"


def test_sold_ticket_price_is_fixed(service, session):
    ticket = service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    service.set_pricing(StrategyFactory.create("special"))
    assert service.ticket(ticket.id).price == ticket.price


def test_strategy_factory():
    assert isinstance(StrategyFactory.create("special"), SpecialPricing)
    with pytest.raises(ValidationError):
        StrategyFactory.create("night")


def test_strategy_factory_auto_choice_by_date():
    saturday = datetime(2026, 11, 28, 19, tzinfo=UTC)
    monday = datetime(2026, 11, 30, 19, tzinfo=UTC)
    assert StrategyFactory.for_start(saturday).name == "weekend"
    assert StrategyFactory.for_start(monday).name == "weekday"