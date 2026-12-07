import logging
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.database import db
from app.errors import AppError, ConflictError, NotFoundError, ValidationError
from app.models import ACTIVE_STATUSES, BOOKING_STATUSES, ROOM_TYPES, Booking, Guest, Room
from app.repositories import BookingRepository, GuestRepository, RoomRepository

logger = logging.getLogger(__name__)


def require_str(data, field, max_length):
    value = data.get(field)
    if value is None or str(value).strip() == "":
        raise ValidationError(f"Поле '{field}' обязательно")
    value = str(value).strip()
    if len(value) > max_length:
        raise ValidationError(f"Поле '{field}' не должно превышать {max_length} символов")
    return value


def optional_str(data, field, max_length, default=""):
    value = data.get(field)
    if value is None or str(value).strip() == "":
        return default
    value = str(value).strip()
    if len(value) > max_length:
        raise ValidationError(f"Поле '{field}' не должно превышать {max_length} символов")
    return value


def parse_int(data, field, minimum=None, maximum=None, default=None):
    value = data.get(field)
    if value is None or value == "":
        if default is not None:
            return default
        raise ValidationError(f"Поле '{field}' обязательно")
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Поле '{field}' должно быть целым числом")
    if minimum is not None and number < minimum:
        raise ValidationError(f"Поле '{field}' должно быть не меньше {minimum}")
    if maximum is not None and number > maximum:
        raise ValidationError(f"Поле '{field}' должно быть не больше {maximum}")
    return number


def parse_price(data, field):
    value = data.get(field)
    if value is None or value == "":
        raise ValidationError(f"Поле '{field}' обязательно")
    try:
        price = Decimal(str(value))
    except InvalidOperation:
        raise ValidationError(f"Поле '{field}' должно быть числом")
    if not price.is_finite() or price <= 0:
        raise ValidationError(f"Поле '{field}' должно быть больше нуля")
    if price > Decimal("1000000"):
        raise ValidationError(f"Поле '{field}' слишком большое")
    return price.quantize(Decimal("0.01"))


def parse_date(value, field):
    if value is None or str(value).strip() == "":
        raise ValidationError(f"Поле '{field}' обязательно")
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError(f"Поле '{field}' должно быть датой в формате ГГГГ-ММ-ДД")


def parse_bool(value, default=True):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "on", "yes")


class BaseService:
    def count(self):
        return self.repository.count()

    @contextmanager
    def _transaction(self):
        try:
            yield
            db.session.commit()
        except AppError:
            db.session.rollback()
            raise
        except IntegrityError:
            db.session.rollback()
            raise ConflictError("Нарушение ограничений базы данных")
        except SQLAlchemyError:
            db.session.rollback()
            logger.exception("Ошибка базы данных")
            raise AppError("Внутренняя ошибка базы данных")


class RoomService(BaseService):
    def __init__(self):
        self.repository = RoomRepository()

    def list_rooms(self, params):
        min_capacity = None
        if params.get("capacity"):
            min_capacity = parse_int(params, "capacity", minimum=1)
        room_type = params.get("room_type") or None
        if room_type and room_type not in ROOM_TYPES:
            raise ValidationError("Неизвестный тип номера")
        return self.repository.list(
            search=params.get("search"),
            room_type=room_type,
            min_capacity=min_capacity,
            sort=params.get("sort"),
        )

    def get_room(self, room_id):
        room = self.repository.get(room_id)
        if room is None:
            raise NotFoundError(f"Номер с id={room_id} не найден")
        return room

    def create_room(self, data):
        room = Room()
        with self._transaction():
            self._apply(room, data, creating=True)
            self.repository.add(room)
        logger.info("Создан номер %s (id=%s)", room.number, room.id)
        return room

    def update_room(self, room_id, data):
        room = self.get_room(room_id)
        with self._transaction():
            self._apply(room, data, creating=False)
        logger.info("Обновлён номер id=%s", room.id)
        return room

    def delete_room(self, room_id):
        room = self.get_room(room_id)
        if room.bookings:
            raise ConflictError("Нельзя удалить номер, у которого есть бронирования")
        with self._transaction():
            self.repository.delete(room)
        logger.info("Удалён номер id=%s", room_id)

    def _apply(self, room, data, creating):
        if creating or "number" in data:
            number = require_str(data, "number", 10)
            existing = self.repository.get_by_number(number)
            if existing is not None and existing.id != room.id:
                raise ConflictError(f"Номер {number} уже существует")
            room.number = number
        if creating or "room_type" in data:
            room_type = data.get("room_type") or "standard"
            if room_type not in ROOM_TYPES:
                raise ValidationError("Неизвестный тип номера")
            room.room_type = room_type
        if creating or "capacity" in data:
            room.capacity = parse_int(data, "capacity", minimum=1, maximum=10, default=2)
        if creating or "floor" in data:
            room.floor = parse_int(data, "floor", minimum=1, maximum=100, default=1)
        if creating or "price_per_night" in data:
            room.price_per_night = parse_price(data, "price_per_night")
        if creating or "is_active" in data:
            room.is_active = parse_bool(data.get("is_active"))


class GuestService(BaseService):
    def __init__(self):
        self.repository = GuestRepository()

    def list_guests(self, params):
        return self.repository.list(search=params.get("search"), sort=params.get("sort"))

    def get_guest(self, guest_id):
        guest = self.repository.get(guest_id)
        if guest is None:
            raise NotFoundError(f"Гость с id={guest_id} не найден")
        return guest

    def create_guest(self, data):
        guest = Guest()
        with self._transaction():
            self._apply(guest, data, creating=True)
            self.repository.add(guest)
        logger.info("Создан гость id=%s", guest.id)
        return guest

    def update_guest(self, guest_id, data):
        guest = self.get_guest(guest_id)
        with self._transaction():
            self._apply(guest, data, creating=False)
        logger.info("Обновлён гость id=%s", guest.id)
        return guest

    def delete_guest(self, guest_id):
        guest = self.get_guest(guest_id)
        if guest.bookings:
            raise ConflictError("Нельзя удалить гостя, у которого есть бронирования")
        with self._transaction():
            self.repository.delete(guest)
        logger.info("Удалён гость id=%s", guest_id)

    def _apply(self, guest, data, creating):
        if creating or "full_name" in data:
            guest.full_name = require_str(data, "full_name", 120)
        if creating or "email" in data:
            email = require_str(data, "email", 120).lower()
            if "@" not in email or "." not in email.split("@")[-1]:
                raise ValidationError("Некорректный email")
            existing = self.repository.get_by_email(email)
            if existing is not None and existing.id != guest.id:
                raise ConflictError(f"Гость с email {email} уже существует")
            guest.email = email
        if creating or "phone" in data:
            guest.phone = optional_str(data, "phone", 20)


class BookingService(BaseService):
    def __init__(self):
        self.repository = BookingRepository()
        self.rooms = RoomRepository()
        self.guests = GuestRepository()

    def list_bookings(self, params):
        room_id = parse_int(params, "room_id", minimum=1) if params.get("room_id") else None
        guest_id = parse_int(params, "guest_id", minimum=1) if params.get("guest_id") else None
        status = params.get("status") or None
        if status and status not in BOOKING_STATUSES:
            raise ValidationError("Неизвестный статус бронирования")
        return self.repository.list(
            status=status, room_id=room_id, guest_id=guest_id, sort=params.get("sort")
        )

    def get_booking(self, booking_id):
        booking = self.repository.get(booking_id)
        if booking is None:
            raise NotFoundError(f"Бронирование с id={booking_id} не найдено")
        return booking

    def create_booking(self, data):
        room_id = parse_int(data, "room_id", minimum=1)
        guest_id = parse_int(data, "guest_id", minimum=1)
        room = self._get_room(room_id)
        self._get_guest(guest_id)
        booking = Booking(room_id=room_id, guest_id=guest_id)
        with self._transaction():
            self._apply(booking, room, data, creating=True)
            self.repository.add(booking)
        logger.info("Создано бронирование id=%s (номер %s)", booking.id, room.number)
        return booking

    def update_booking(self, booking_id, data):
        booking = self.get_booking(booking_id)
        with self._transaction():
            self._apply(booking, booking.room, data, creating=False)
        logger.info("Обновлено бронирование id=%s", booking.id)
        return booking

    def delete_booking(self, booking_id):
        booking = self.get_booking(booking_id)
        with self._transaction():
            self.repository.delete(booking)
        logger.info("Удалено бронирование id=%s", booking_id)

    def _get_room(self, room_id):
        room = self.rooms.get(room_id)
        if room is None:
            raise NotFoundError(f"Номер с id={room_id} не найден")
        return room

    def _get_guest(self, guest_id):
        guest = self.guests.get(guest_id)
        if guest is None:
            raise NotFoundError(f"Гость с id={guest_id} не найден")
        return guest

    def _apply(self, booking, room, data, creating):
        if creating or "check_in" in data:
            booking.check_in = parse_date(data.get("check_in"), "check_in")
        if creating or "check_out" in data:
            booking.check_out = parse_date(data.get("check_out"), "check_out")
        if booking.check_out <= booking.check_in:
            raise ValidationError("Дата выезда должна быть позже даты заезда")
        if creating or "guests_count" in data:
            booking.guests_count = parse_int(data, "guests_count", minimum=1, default=1)
        if booking.guests_count > room.capacity:
            raise ValidationError("Количество гостей превышает вместимость номера")
        if creating or "status" in data:
            status = data.get("status") or "booked"
            if status not in BOOKING_STATUSES:
                raise ValidationError("Неизвестный статус бронирования")
            booking.status = status
        if booking.status in ACTIVE_STATUSES:
            if not room.is_active:
                raise ConflictError("Номер недоступен для бронирования")
            overlaps = self.repository.find_overlaps(
                room.id, booking.check_in, booking.check_out, exclude_id=booking.id
            )
            if overlaps:
                raise ConflictError("Номер уже занят на выбранные даты")
        nights = (booking.check_out - booking.check_in).days
        booking.total_price = (room.price_per_night * nights).quantize(Decimal("0.01"))