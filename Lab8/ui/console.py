# ui/console.py
from __future__ import annotations

from errors import DomainError
from factories.strategy_factory import StrategyFactory
from models.enums import parse_status
from services.booking_service import BookingService


class ConsoleApp:
    def __init__(self, service: BookingService):
        self._service = service
        self._actions = {
            "1": self._show_sessions,
            "2": self._show_hall,
            "3": self._show_price,
            "4": self._sell,
            "5": self._reserve,
            "6": self._confirm,
            "7": self._return,
            "8": self._show_tickets,
            "9": self._switch_pricing,
            "10": self._show_history,
            "11": self._undo,
        }

    def run(self):
        try:
            while True:
                self._menu()
                choice = input("> ").strip()
                if choice == "0":
                    print("Выход.")
                    return
                action = self._actions.get(choice)
                if action is None:
                    print("Нет такого пункта меню.")
                    continue
                try:
                    action()
                except (DomainError, ValueError) as exc:
                    print(f"Ошибка: {exc}")
        except (KeyboardInterrupt, EOFError):
            print("\nВыход.")

    def _menu(self):
        print(f"\n=== КИНОТЕАТР (тариф: {self._service.pricing_name}) ===")
        print("1. Афиша            2. Схема зала       3. Цена билета")
        print("4. Продать билет    5. Забронировать    6. Выкупить бронь")
        print("7. Вернуть билет    8. Билеты/выручка   9. Сменить тариф")
        print("10. История команд  11. undo            0. Выход")

    @staticmethod
    def _ask(prompt, default=""):
        suffix = f" [{default}]" if default else ""
        return input(f"{prompt}{suffix}: ").strip() or default

    def _show_sessions(self):
        for s in self._service.sessions():
            free = s.capacity - len(s.occupied)
            print(f"  {s.id}  {s.start:%Y-%m-%d %H:%M}  {s.movie:26} зал {s.hall}"
                  f"  база {s.base_price} руб.  свободно {free}/{s.capacity}")

    def _show_hall(self):
        for line in self._service.hall_map(self._ask("ID сеанса")):
            print("  " + line)
        print("  ('.' — свободно, 'X' — занято)")

    def _show_price(self):
        session_id = self._ask("ID сеанса")
        for kind in ("regular", "vip", "student"):
            print(f"  {kind:8} {self._service.price(session_id, kind)} руб.")

    def _sell(self):
        self._issue("sell")

    def _reserve(self):
        self._issue("reserve")

    def _issue(self, mode):
        session_id = self._ask("ID сеанса")
        kind = self._ask("Вид билета (regular/vip/student)", "regular")
        row = int(self._ask("Ряд", "1"))
        seat = int(self._ask("Место", "1"))
        customer = self._ask("Покупатель", "Гость")
        card = self._ask("Номер студенческого") if kind == "student" else None
        method = self._service.sell_ticket if mode == "sell" else self._service.reserve_ticket
        ticket = method(session_id, kind, row, seat, customer, student_card=card)
        print(f"  {type(ticket).__name__} {ticket.id}: место {ticket.place},"
              f" {ticket.price} руб., статус {ticket.status.value}")

    def _confirm(self):
        ticket = self._service.confirm_reservation(self._ask("ID билета"))
        print(f"  Бронь выкуплена: {ticket.id}, статус {ticket.status.value}")

    def _return(self):
        refund = self._service.return_ticket(self._ask("ID билета"))
        print(f"  Возврат оформлен, к возврату {refund} руб.")

    def _show_tickets(self):
        session_id = self._ask("Фильтр по сеансу (пусто — все)") or None
        status_raw = self._ask("Фильтр по статусу (reserved/sold/returned, пусто — все)")
        status = parse_status(status_raw) if status_raw else None
        tickets = self._service.tickets(session_id=session_id, status=status)
        if not tickets:
            print("  Билетов нет.")
        for t in tickets:
            print(f"  {t.id}  {t.kind.value:8} {t.status.value:9} место {t.place:5}"
                  f" {t.price} руб.  {t.customer}")
        print(f"  Выручка (проданные): {self._service.revenue(session_id)} руб.")

    def _switch_pricing(self):
        names = StrategyFactory.available()
        print("  Доступные тарифы:", ", ".join(names))
        name = self._ask("Тариф", self._service.pricing_name)
        self._service.set_pricing(StrategyFactory.create(name))
        print(f"  Тариф изменён: {self._service.pricing_name}")

    def _show_history(self):
        history = self._service.history()
        if not history:
            print("  История пуста.")
        for i, name in enumerate(history, 1):
            print(f"  {i}. {name}")

    def _undo(self):
        print(f"  Последняя операция отменена: {self._service.undo()}")