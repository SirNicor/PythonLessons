from datetime import date
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.entities import Booking, Guest, Room
from app.repositories.repositories import (
    BookingRepository,
    GuestRepository,
    RoomRepository,
)


class GuestService:
    def __init__(self, session: Session):
        self.session = session
        self.repo = GuestRepository(session)

    def register(self, full_name: str, email: str, phone: str) -> Guest:
        if not full_name.strip():
            raise ValueError("Имя гостя не может быть пустым")
        if "@" not in email:
            raise ValueError("Некорректный email")
        try:
            guest = self.repo.create(
                full_name.strip(), email.strip().lower(), phone.strip()
            )
            self.session.commit()
            return guest
        except IntegrityError:
            self.session.rollback()
            raise ValueError(f"Гость с email {email} уже существует")

    def find_by_email(self, email: str) -> Guest | None:
        return self.repo.get_by_email(email.strip().lower())

    def get(self, guest_id: int) -> Guest:
        guest = self.repo.get_by_id(guest_id)
        if guest is None:
            raise ValueError(f"Гость с id={guest_id} не найден")
        return guest

    def list_all(self) -> list[Guest]:
        return self.repo.get_all()

    def search(self, fragment: str) -> list[Guest]:
        return self.repo.search_by_name(fragment)

    def update_phone(self, guest_id: int, phone: str) -> Guest:
        guest = self.get(guest_id)
        if not phone.strip():
            raise ValueError("Телефон не может быть пустым")
        try:
            self.repo.update(guest, phone=phone.strip())
            self.session.commit()
            return guest
        except IntegrityError:
            self.session.rollback()
            raise ValueError("Нарушение ограничения уникальности")

    def delete(self, guest_id: int) -> None:
        guest = self.get(guest_id)
        try:
            self.repo.delete(guest)
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            raise ValueError("Не удалось удалить гостя: нарушение целостности")


class RoomService:
    def __init__(self, session: Session):
        self.session = session
        self.repo = RoomRepository(session)

    def add_room(self, number: str, capacity: int, price: Decimal) -> Room:
        if capacity <= 0:
            raise ValueError("Вместимость должна быть положительной")
        if price <= 0:
            raise ValueError("Цена должна быть положительной")
        try:
            room = self.repo.create(number.strip(), capacity, price)
            self.session.commit()
            return room
        except IntegrityError:
            self.session.rollback()
            raise ValueError(f"Номер {number} уже существует")

    def find_by_number(self, number: str) -> Room | None:
        return self.repo.get_by_number(number)

    def get(self, room_id: int) -> Room:
        room = self.repo.get_by_id(room_id)
        if room is None:
            raise ValueError(f"Номер с id={room_id} не найден")
        return room

    def change_price(self, room_id: int, price: Decimal) -> Room:
        room = self.get(room_id)
        if price <= 0:
            raise ValueError("Цена должна быть положительной")
        try:
            self.repo.update(room, price_per_night=price)
            self.session.commit()
            return room
        except IntegrityError:
            self.session.rollback()
            raise ValueError("Нарушение ограничения цены")

    def filter_rooms(self, min_price: Decimal, min_capacity: int) -> list[Room]:
        return self.repo.filter_rooms(min_price, min_capacity)

    def list_sorted(self, field: str, descending: bool = False) -> list[Room]:
        if field not in RoomRepository.SORT_FIELDS:
            raise ValueError(f"Неизвестное поле сортировки: {field}")
        return self.repo.get_sorted(field, descending)


class BookingService:
    def __init__(self, session: Session):
        self.session = session
        self.guests = GuestRepository(session)
        self.rooms = RoomRepository(session)
        self.bookings = BookingRepository(session)

    def get(self, booking_id: int) -> Booking:
        booking = self.bookings.get_by_id(booking_id)
        if booking is None:
            raise ValueError(f"Бронирование с id={booking_id} не найдено")
        return booking

    def create_booking(
        self, guest_id: int, room_id: int, check_in: date, check_out: date
    ) -> Booking:
        if check_in >= check_out:
            raise ValueError("Дата выезда должна быть позже даты заезда")
        if self.guests.get_by_id(guest_id) is None:
            raise ValueError(f"Гость с id={guest_id} не найден")
        room = self.rooms.get_by_id(room_id)
        if room is None:
            raise ValueError(f"Номер с id={room_id} не найден")
        if self.bookings.find_overlaps(room_id, check_in, check_out):
            raise ValueError("Номер уже забронирован на выбранные даты")
        try:
            booking = self.bookings.create(
                guest_id, room_id, check_in, check_out, "CONFIRMED"
            )
            self.rooms.update(room, status="RESERVED")
            self.session.commit()
            return booking
        except IntegrityError:
            self.session.rollback()
            raise ValueError("Ошибка целостности при создании бронирования")

    def cancel_booking(self, booking_id: int) -> Booking:
        booking = self.get(booking_id)
        if booking.status == "CANCELLED":
            raise ValueError("Бронирование уже отменено")
        try:
            self.bookings.update_status(booking, "CANCELLED")
            self.rooms.update(booking.room, status="AVAILABLE")
            self.session.commit()
            return booking
        except IntegrityError:
            self.session.rollback()
            raise ValueError("Ошибка целостности при отмене бронирования")

    def transfer_booking(self, booking_id: int, new_room_id: int) -> Booking:
        booking = self.get(booking_id)
        if booking.status == "CANCELLED":
            raise ValueError("Нельзя переселить отменённое бронирование")
        if new_room_id == booking.room_id:
            raise ValueError("Гость уже размещён в этом номере")
        new_room = self.rooms.get_by_id(new_room_id)
        if new_room is None:
            raise ValueError(f"Номер с id={new_room_id} не найден")
        try:
            old_room = booking.room
            self.bookings.update_status(booking, "CANCELLED")
            self.rooms.update(old_room, status="AVAILABLE")
            if self.bookings.find_overlaps(
                new_room_id, booking.check_in_date, booking.check_out_date
            ):
                raise ValueError("Новый номер занят на даты бронирования")
            new_booking = self.bookings.create(
                booking.guest_id,
                new_room_id,
                booking.check_in_date,
                booking.check_out_date,
                "CONFIRMED",
            )
            self.rooms.update(new_room, status="RESERVED")
            self.session.commit()
            return new_booking
        except (ValueError, IntegrityError):
            self.session.rollback()
            raise

    def guest_bookings(self, guest_id: int) -> list[Booking]:
        if self.guests.get_by_id(guest_id) is None:
            raise ValueError(f"Гость с id={guest_id} не найден")
        return self.bookings.get_by_guest(guest_id)

    def total_cost(self, booking_id: int) -> Decimal:
        booking = self.get(booking_id)
        nights = (booking.check_out_date - booking.check_in_date).days
        return nights * booking.room.price_per_night

    def reset_demo_data(self) -> None:
        for booking in self.bookings.get_all():
            self.bookings.delete(booking)
        for room in self.rooms.get_all():
            self.rooms.update(room, status="AVAILABLE")
        self.session.commit()