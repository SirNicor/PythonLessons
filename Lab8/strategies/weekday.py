# strategies/weekday.py
from decimal import Decimal

from models.entities import Session
from models.enums import TicketKind
from models.money import money


class WeekdayPricing:
    name = "weekday"

    _kind_factor = {
        TicketKind.REGULAR: Decimal("1.00"),
        TicketKind.VIP: Decimal("1.60"),
        TicketKind.STUDENT: Decimal("0.70"),
    }

    def calculate(self, session: Session, kind: TicketKind) -> Decimal:
        return money(session.base_price * self._kind_factor[kind])