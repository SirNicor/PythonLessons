from app.database import db

ROOM_TYPES = ("standard", "comfort", "lux")
BOOKING_STATUSES = ("booked", "checked_in", "checked_out", "cancelled")
ACTIVE_STATUSES = ("booked", "checked_in")

ROOM_TYPE_LABELS = {"standard": "Стандарт", "comfort": "Комфорт", "lux": "Люкс"}
STATUS_LABELS = {
    "booked": "Забронировано",
    "checked_in": "Заселён",
    "checked_out": "Выехал",
    "cancelled": "Отменено",
}


class Room(db.Model):
    __tablename__ = "rooms"

    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(10), unique=True, nullable=False)
    room_type = db.Column(db.String(20), nullable=False, default="standard")
    capacity = db.Column(db.Integer, nullable=False, default=2)
    floor = db.Column(db.Integer, nullable=False, default=1)
    price_per_night = db.Column(db.Numeric(10, 2), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    bookings = db.relationship("Booking", back_populates="room")

    def to_dict(self):
        return {
            "id": self.id,
            "number": self.number,
            "room_type": self.room_type,
            "capacity": self.capacity,
            "floor": self.floor,
            "price_per_night": float(self.price_per_night),
            "is_active": self.is_active,
        }


class Guest(db.Model):
    __tablename__ = "guests"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False, default="")

    bookings = db.relationship("Booking", back_populates="guest")

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
        }


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False)
    guest_id = db.Column(db.Integer, db.ForeignKey("guests.id"), nullable=False)
    check_in = db.Column(db.Date, nullable=False)
    check_out = db.Column(db.Date, nullable=False)
    guests_count = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="booked")
    total_price = db.Column(db.Numeric(10, 2), nullable=False, default=0)

    room = db.relationship("Room", back_populates="bookings")
    guest = db.relationship("Guest", back_populates="bookings")

    def to_dict(self):
        return {
            "id": self.id,
            "room_id": self.room_id,
            "guest_id": self.guest_id,
            "room_number": self.room.number,
            "guest_name": self.guest.full_name,
            "check_in": self.check_in.isoformat(),
            "check_out": self.check_out.isoformat(),
            "guests_count": self.guests_count,
            "status": self.status,
            "total_price": float(self.total_price),
        }