# interfaces/pricing.py
from decimal import Decimal
from typing import Protocol

from models.entities import Session
from models.enums import TicketKind


class PricingStrategy(Protocol):
    name: str

    def calculate(self, session: Session, kind: TicketKind) -> Decimal: ...