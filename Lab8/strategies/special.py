# strategies/special.py
from decimal import Decimal

from models.entities import Session
from models.enums import TicketKind
from models.money import money


class SpecialPricing:
    name = "special"

    _promo = Decimal("0.60")
    _kind_factor = {
        TicketKind.REGULAR: Decimal("1.00"),
        TicketKind.VIP: Decimal("1.20"),
        TicketKind.STUDENT: Decimal("0.90"),
    }

    def calculate(self, session: Session, kind: TicketKind) -> Decimal:
        return money(session.base_price * self._promo * self._kind_factor[kind])