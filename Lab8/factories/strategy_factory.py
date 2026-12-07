# factories/strategy_factory.py
from datetime import datetime
from typing import Callable, ClassVar

from errors import ValidationError
from interfaces.pricing import PricingStrategy
from strategies.special import SpecialPricing
from strategies.weekday import WeekdayPricing
from strategies.weekend import WeekendPricing


class StrategyFactory:
    _registry: ClassVar[dict[str, Callable[[], PricingStrategy]]] = {
        "weekday": WeekdayPricing,
        "weekend": WeekendPricing,
        "special": SpecialPricing,
    }

    @classmethod
    def available(cls):
        return list(cls._registry)

    @classmethod
    def create(cls, name):
        try:
            builder = cls._registry[name]
        except KeyError:
            raise ValidationError(
                f"Неизвестный тариф: {name!r}. Доступно: {', '.join(cls._registry)}"
            ) from None
        return builder()

    @classmethod
    def register(cls, name, builder):
        cls._registry[name] = builder

    @classmethod
    def for_start(cls, start):
        return cls.create("weekend" if start.weekday() >= 5 else "weekday")