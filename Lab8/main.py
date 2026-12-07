# main.py
from __future__ import annotations

import argparse
from pathlib import Path

from factories.strategy_factory import StrategyFactory
from factories.ticket_factory import TicketFactory
from interfaces.repository import Repository
from models.entities import Session, Ticket
from repositories.file_repository import FileRepository
from repositories.memory_repository import InMemoryRepository
from repositories.serialization import (
    session_from_dict,
    session_to_dict,
    ticket_from_dict,
    ticket_to_dict,
)
from seed import seed_sessions
from services.booking_service import BookingService
from ui.console import ConsoleApp


def build_repositories(storage, data_dir):
    if storage == "file":
        return (
            FileRepository(data_dir / "sessions.json", session_to_dict, session_from_dict),
            FileRepository(data_dir / "tickets.json", ticket_to_dict, ticket_from_dict),
        )
    return InMemoryRepository(), InMemoryRepository()


def build_service(storage, pricing, data_dir):
    sessions, tickets = build_repositories(storage, data_dir)
    seed_sessions(sessions)
    return BookingService(sessions, tickets, TicketFactory(), StrategyFactory.create(pricing))


def run_demo(service, storage):
    print(f"Хранилище: {storage}")
    print("\n=== Repository: афиша ===")
    for s in service.sessions():
        print(f"  {s.id} {s.start:%Y-%m-%d %H:%M} {s.movie:26} база {s.base_price} руб.")
    session = service.sessions()[0]

    print("\n=== Factory: три вида билета на один сеанс ===")
    regular = service.sell_ticket(session.id, "regular", 1, 1, "Иванов")
    vip = service.sell_ticket(session.id, "vip", 2, 3, "Петров")
    student = service.sell_ticket(session.id, "student", 3, 4, "Сидоров", student_card="СТ-2026-017")
    for t in (regular, vip, student):
        print(f"  {t.id} {type(t).__name__:14} место {t.place:5} {t.price} руб. {t.status.value}")

    print("\n=== Strategy: один сеанс, три тарифа ===")
    for name in StrategyFactory.available():
        service.set_pricing(StrategyFactory.create(name))
        print(f"  {name:8} regular={service.price(session.id,'regular'):>7}"
              f"  vip={service.price(session.id,'vip'):>7}"
              f"  student={service.price(session.id,'student'):>7}")
    service.set_pricing(StrategyFactory.create("weekday"))

    print("\n=== Схема зала после продаж ===")
    for line in service.hall_map(session.id):
        print("  " + line)

    print("\n=== Command: бронь -> выкуп -> возврат VIP ===")
    reserved = service.reserve_ticket(session.id, "regular", 5, 5, "Кузнецов")
    service.confirm_reservation(reserved.id)
    print(f"  Бронь {reserved.id} выкуплена")
    print(f"  Возврат VIP {vip.id}: к возврату {service.return_ticket(vip.id)} руб. (штраф 50 %)")
    print(f"  Выручка: {service.revenue()} руб.")

    print("\n=== История команд ===")
    for i, name in enumerate(service.history(), 1):
        print(f"  {i}. {name}")

    print("\n=== undo ===")
    print("  отменена:", service.undo())
    print(f"  билет {vip.id} снова {service.ticket(vip.id).status.value},"
          f" место {vip.place} занято: {not service.session(session.id).is_free(vip.row, vip.seat)}")
    print("  отменена:", service.undo())
    print(f"  билет {reserved.id} снова {service.ticket(reserved.id).status.value}")
    print(f"  Выручка: {service.revenue()} руб.")
    print("  История:", service.history())


def main():
    parser = argparse.ArgumentParser(description="Кинотеатр: лабораторная №8, вариант 4")
    parser.add_argument("--storage", choices=["memory", "file"])
    parser.add_argument("--pricing", choices=StrategyFactory.available())
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    storage = args.storage
    if storage is None:
        print("Выберите хранилище:\n1. Память\n2. Файл")
        storage = "file" if input("> ").strip() == "2" else "memory"
    pricing = args.pricing or "weekday"

    data_dir = Path("data") / ("demo" if args.demo else "app")
    if args.demo and storage == "file":
        data_dir.mkdir(parents=True, exist_ok=True)
        for old in data_dir.glob("*.json"):
            old.unlink()

    service = build_service(storage, pricing, data_dir)
    if args.demo:
        run_demo(service, storage)
    else:
        print(f"Хранилище: {storage}; тариф: {service.pricing_name}")
        ConsoleApp(service).run()


if __name__ == "__main__":
    main()