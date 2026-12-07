# strategies/weekend.py
from decimal import Decimal

from models.entities import Session
from models.enums import TicketKind
from models.money import money


class WeekendPricing:
    name = "weekend"

    _peak = Decimal("1.30")
    _kind_factor = {
        TicketKind.REGULAR: Decimal("1.00"),
        TicketKind.VIP: Decimal("1.70"),
        TicketKind.STUDENT: Decimal("0.85"),
    }

    def calculate(self, session: Session, kind: TicketKind) -> Decimal:
        return money(session.base_price * self._peak * self._kind_factor[kind])