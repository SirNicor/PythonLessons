from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal, init_db
from app.repositories.repositories import BookingRepository
from app.services.services import BookingService, GuestService, RoomService


def ensure_guest(service, full_name, email, phone):
    guest = service.find_by_email(email)
    if guest is None:
        guest = service.register(full_name, email, phone)
    return guest


def ensure_room(service, number, capacity, price):
    room = service.find_by_number(number)
    if room is None:
        room = service.add_room(number, capacity, price)
    return room


def main():
    init_db()
    with SessionLocal() as session:
        guests = GuestService(session)
        rooms = RoomService(session)
        bookings = BookingService(session)

        print("=== 1. Подготовка данных ===")
        bookings.reset_demo_data()
        ivan = ensure_guest(guests, "Иван Петров", "ivan@example.com", "+79001112233")
        anna = ensure_guest(guests, "Анна Смирнова", "anna@example.com", "+79002223344")
        r101 = ensure_room(rooms, "101", 2, Decimal("5000.00"))
        r102 = ensure_room(rooms, "102", 1, Decimal("3000.00"))
        r201 = ensure_room(rooms, "201", 3, Decimal("8000.00"))
        print(f"Гости: {ivan.full_name} (id={ivan.id}), {anna.full_name} (id={anna.id})")
        print(f"Номера: {r101.number}, {r102.number}, {r201.number}")

        print("\n=== 2. Обработка дубликата ===")
        try:
            guests.register("Дубликат", "ivan@example.com", "+70000000000")
        except ValueError as error:
            print(f"Ожидаемая ошибка: {error}")

        print("\n=== 3. Получение по ID ===")
        found = guests.get(ivan.id)
        print(f"id={found.id}: {found.full_name}, {found.email}")

        print("\n=== 4. Список гостей ===")
        for guest in guests.list_all():
            print(f"{guest.id}: {guest.full_name}, {guest.email}")

        print("\n=== 5. Изменение ===")
        updated = guests.update_phone(ivan.id, "+79009998877")
        print(f"Новый телефон Ивана: {updated.phone}")
        r102 = rooms.change_price(r102.id, Decimal("3500.00"))
        print(f"Новая цена номера {r102.number}: {r102.price_per_night}")

        print("\n=== 6. Поиск по фрагменту имени ===")
        for guest in guests.search("Смирнова"):
            print(f"Найден: {guest.full_name}")

        print("\n=== 7. Фильтрация: цена >= 4000 и вместимость >= 2 ===")
        for room in rooms.filter_rooms(Decimal("4000"), 2):
            print(f"Номер {room.number}: {room.price_per_night} руб., мест: {room.capacity}")

        print("\n=== 8. Сортировка по цене ===")
        for room in rooms.list_sorted("price", descending=False):
            print(f"ASC  {room.number}: {room.price_per_night}")
        for room in rooms.list_sorted("price", descending=True):
            print(f"DESC {room.number}: {room.price_per_night}")

        print("\n=== 9. Транзакция: бронирование + смена статуса номера ===")
        check_in = date.today() + timedelta(days=1)
        check_out = check_in + timedelta(days=3)
        b1 = bookings.create_booking(ivan.id, r101.id, check_in, check_out)
        print(f"Бронь id={b1.id}, номер 101, статус номера: {rooms.get(r101.id).status}")

        print("\n=== 10. Пересечение бронирований ===")
        try:
            bookings.create_booking(
                anna.id, r101.id, check_in + timedelta(days=1), check_out + timedelta(days=2)
            )
        except ValueError as error:
            print(f"Ожидаемая ошибка: {error}")
        b2 = bookings.create_booking(anna.id, r102.id, check_in, check_out)
        print(f"Анна заселена в свободный номер 102, бронь id={b2.id}")

        print("\n=== 11. Связанные данные: все брони гостя ===")
        for booking in bookings.guest_bookings(ivan.id):
            print(
                f"Бронь {booking.id}: номер {booking.room.number}, "
                f"{booking.check_in_date} - {booking.check_out_date}, {booking.status}"
            )

        print("\n=== 12. Rollback: переселение в занятый номер ===")
        try:
            bookings.transfer_booking(b1.id, r102.id)
        except ValueError as error:
            print(f"Ожидаемая ошибка: {error}")
        print(
            f"После отката: бронь {b1.id} статус {bookings.get(b1.id).status}, "
            f"номер 101 статус {rooms.get(r101.id).status}"
        )

        print("\n=== 13. Успешное переселение (атомарная операция) ===")
        b3 = bookings.transfer_booking(b1.id, r201.id)
        print(
            f"Старая бронь {b1.id}: {bookings.get(b1.id).status}, "
            f"новая бронь {b3.id}: {b3.status}, "
            f"номер 101: {rooms.get(r101.id).status}, номер 201: {rooms.get(r201.id).status}"
        )

        print("\n=== 14. Расчёт стоимости проживания ===")
        print(f"Бронь {b3.id}: {bookings.total_cost(b3.id)} руб.")

        print("\n=== 15. Нарушение внешнего ключа ===")
        try:
            BookingRepository(session).create(999999, r101.id, check_in, check_out, "CONFIRMED")
            session.commit()
        except IntegrityError:
            session.rollback()
            print("Ожидаемая ошибка: нарушение внешнего ключа (guest_id=999999)")

        print("\n=== 16. Некорректные входные данные ===")
        try:
            bookings.create_booking(ivan.id, r101.id, check_out, check_in)
        except ValueError as error:
            print(f"Ожидаемая ошибка: {error}")

        print("\n=== 17. Отсутствие объекта ===")
        try:
            guests.get(999999)
        except ValueError as error:
            print(f"Ожидаемая ошибка: {error}")

        print("\n=== 18. Отмена бронирования (транзакция) ===")
        bookings.cancel_booking(b2.id)
        print(f"Бронь {b2.id}: {bookings.get(b2.id).status}, номер 102: {rooms.get(r102.id).status}")

        print("\n=== 19. Удаление гостя (каскадное удаление броней) ===")
        guests.delete(anna.id)
        print(f"Осталось гостей: {len(guests.list_all())}")


if __name__ == "__main__":
    main()