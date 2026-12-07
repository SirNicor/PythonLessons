from sqlalchemy import func, select

from app.database import db
from app.models import ACTIVE_STATUSES, Booking, Guest, Room


class RoomRepository:
    SORTS = {
        "number_asc": Room.number.asc(),
        "price_asc": Room.price_per_night.asc(),
        "price_desc": Room.price_per_night.desc(),
        "capacity_desc": Room.capacity.desc(),
    }

    def get(self, room_id):
        return db.session.get(Room, room_id)

    def get_by_number(self, number):
        return db.session.scalar(select(Room).where(Room.number == number))

    def list(self, search=None, room_type=None, min_capacity=None, sort=None):
        stmt = select(Room)
        if search:
            stmt = stmt.where(Room.number.ilike(f"%{search}%"))
        if room_type:
            stmt = stmt.where(Room.room_type == room_type)
        if min_capacity:
            stmt = stmt.where(Room.capacity >= min_capacity)
        stmt = stmt.order_by(self.SORTS.get(sort, Room.number.asc()))
        return list(db.session.scalars(stmt))

    def count(self):
        return db.session.scalar(select(func.count(Room.id)))

    def add(self, room):
        db.session.add(room)

    def delete(self, room):
        db.session.delete(room)


class GuestRepository:
    SORTS = {
        "name_asc": Guest.full_name.asc(),
        "name_desc": Guest.full_name.desc(),
    }

    def get(self, guest_id):
        return db.session.get(Guest, guest_id)

    def get_by_email(self, email):
        return db.session.scalar(select(Guest).where(Guest.email == email))

    def list(self, search=None, sort=None):
        stmt = select(Guest)
        if search:
            pattern = f"%{search}%"
            stmt = stmt.where(Guest.full_name.ilike(pattern) | Guest.email.ilike(pattern))
        stmt = stmt.order_by(self.SORTS.get(sort, Guest.full_name.asc()))
        return list(db.session.scalars(stmt))

    def count(self):
        return db.session.scalar(select(func.count(Guest.id)))

    def add(self, guest):
        db.session.add(guest)

    def delete(self, guest):
        db.session.delete(guest)


class BookingRepository:
    SORTS = {
        "check_in_asc": Booking.check_in.asc(),
        "check_in_desc": Booking.check_in.desc(),
        "price_desc": Booking.total_price.desc(),
    }

    def get(self, booking_id):
        return db.session.get(Booking, booking_id)

    def list(self, status=None, room_id=None, guest_id=None, sort=None):
        stmt = select(Booking)
        if status:
            stmt = stmt.where(Booking.status == status)
        if room_id:
            stmt = stmt.where(Booking.room_id == room_id)
        if guest_id:
            stmt = stmt.where(Booking.guest_id == guest_id)
        stmt = stmt.order_by(self.SORTS.get(sort, Booking.check_in.asc()))
        return list(db.session.scalars(stmt))

    def find_overlaps(self, room_id, check_in, check_out, exclude_id=None):
        stmt = select(Booking).where(
            Booking.room_id == room_id,
            Booking.status.in_(ACTIVE_STATUSES),
            Booking.check_in < check_out,
            Booking.check_out > check_in,
        )
        if exclude_id:
            stmt = stmt.where(Booking.id != exclude_id)
        with db.session.no_autoflush:
            return list(db.session.scalars(stmt))

    def count(self):
        return db.session.scalar(select(func.count(Booking.id)))

    def add(self, booking):
        db.session.add(booking)

    def delete(self, booking):
        db.session.delete(booking)