from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.entities import Booking, Guest, Room


class GuestRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, full_name: str, email: str, phone: str) -> Guest:
        guest = Guest(full_name=full_name, email=email, phone=phone)
        self.session.add(guest)
        self.session.flush()
        return guest

    def get_by_id(self, guest_id: int) -> Guest | None:
        return self.session.get(Guest, guest_id)

    def get_by_email(self, email: str) -> Guest | None:
        return self.session.scalar(select(Guest).where(Guest.email == email))

    def get_all(self) -> list[Guest]:
        return list(self.session.scalars(select(Guest).order_by(Guest.id)))

    def search_by_name(self, fragment: str) -> list[Guest]:
        stmt = select(Guest).where(Guest.full_name.ilike(f"%{fragment}%"))
        return list(self.session.scalars(stmt))

    def update(self, guest: Guest, **fields) -> Guest:
        for key, value in fields.items():
            setattr(guest, key, value)
        self.session.flush()
        return guest

    def delete(self, guest: Guest) -> None:
        self.session.delete(guest)
        self.session.flush()


class RoomRepository:
    SORT_FIELDS = {
        "price": Room.price_per_night,
        "capacity": Room.capacity,
        "number": Room.number,
    }

    def __init__(self, session: Session):
        self.session = session

    def create(self, number: str, capacity: int, price_per_night: Decimal) -> Room:
        room = Room(number=number, capacity=capacity, price_per_night=price_per_night)
        self.session.add(room)
        self.session.flush()
        return room

    def get_by_id(self, room_id: int) -> Room | None:
        return self.session.get(Room, room_id)

    def get_by_number(self, number: str) -> Room | None:
        return self.session.scalar(select(Room).where(Room.number == number))

    def get_all(self) -> list[Room]:
        return list(self.session.scalars(select(Room).order_by(Room.id)))

    def filter_rooms(self, min_price: Decimal, min_capacity: int) -> list[Room]:
        stmt = select(Room).where(
            Room.price_per_night >= min_price, Room.capacity >= min_capacity
        )
        return list(self.session.scalars(stmt))

    def get_sorted(self, field: str, descending: bool) -> list[Room]:
        column = self.SORT_FIELDS[field]
        order = column.desc() if descending else column.asc()
        return list(self.session.scalars(select(Room).order_by(order)))

    def update(self, room: Room, **fields) -> Room:
        for key, value in fields.items():
            setattr(room, key, value)
        self.session.flush()
        return room

    def delete(self, room: Room) -> None:
        self.session.delete(room)
        self.session.flush()


class BookingRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(
        self,
        guest_id: int,
        room_id: int,
        check_in: date,
        check_out: date,
        status: str,
    ) -> Booking:
        booking = Booking(
            guest_id=guest_id,
            room_id=room_id,
            check_in_date=check_in,
            check_out_date=check_out,
            status=status,
        )
        self.session.add(booking)
        self.session.flush()
        return booking

    def get_by_id(self, booking_id: int) -> Booking | None:
        return self.session.get(Booking, booking_id)

    def get_all(self) -> list[Booking]:
        stmt = select(Booking).options(
            selectinload(Booking.guest), selectinload(Booking.room)
        )
        return list(self.session.scalars(stmt))

    def get_by_guest(self, guest_id: int) -> list[Booking]:
        stmt = (
            select(Booking)
            .where(Booking.guest_id == guest_id)
            .options(selectinload(Booking.room))
            .order_by(Booking.check_in_date)
        )
        return list(self.session.scalars(stmt))

    def find_overlaps(
        self, room_id: int, check_in: date, check_out: date
    ) -> list[Booking]:
        stmt = select(Booking).where(
            Booking.room_id == room_id,
            Booking.status != "CANCELLED",
            Booking.check_in_date < check_out,
            Booking.check_out_date > check_in,
        )
        return list(self.session.scalars(stmt))

    def update_status(self, booking: Booking, status: str) -> Booking:
        booking.status = status
        self.session.flush()
        return booking

    def delete(self, booking: Booking) -> None:
        self.session.delete(booking)
        self.session.flush()