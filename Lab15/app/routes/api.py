from flask import Blueprint, jsonify, request

from app.errors import ValidationError
from app.services import BookingService, GuestService, RoomService

api = Blueprint("api", __name__, url_prefix="/api")

room_service = RoomService()
guest_service = GuestService()
booking_service = BookingService()


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Тело запроса должно быть JSON-объектом")
    return data


@api.get("/rooms")
def rooms_list():
    return jsonify([room.to_dict() for room in room_service.list_rooms(request.args)])


@api.get("/rooms/<int:room_id>")
def rooms_detail(room_id):
    return jsonify(room_service.get_room(room_id).to_dict())


@api.post("/rooms")
def rooms_create():
    room = room_service.create_room(json_body())
    return jsonify(room.to_dict()), 201


@api.put("/rooms/<int:room_id>")
def rooms_update(room_id):
    room = room_service.update_room(room_id, json_body())
    return jsonify(room.to_dict())


@api.delete("/rooms/<int:room_id>")
def rooms_delete(room_id):
    room_service.delete_room(room_id)
    return jsonify({"message": "Номер удалён"})


@api.get("/guests")
def guests_list():
    return jsonify([guest.to_dict() for guest in guest_service.list_guests(request.args)])


@api.get("/guests/<int:guest_id>")
def guests_detail(guest_id):
    return jsonify(guest_service.get_guest(guest_id).to_dict())


@api.post("/guests")
def guests_create():
    guest = guest_service.create_guest(json_body())
    return jsonify(guest.to_dict()), 201


@api.put("/guests/<int:guest_id>")
def guests_update(guest_id):
    guest = guest_service.update_guest(guest_id, json_body())
    return jsonify(guest.to_dict())


@api.delete("/guests/<int:guest_id>")
def guests_delete(guest_id):
    guest_service.delete_guest(guest_id)
    return jsonify({"message": "Гость удалён"})


@api.get("/bookings")
def bookings_list():
    return jsonify([booking.to_dict() for booking in booking_service.list_bookings(request.args)])


@api.get("/bookings/<int:booking_id>")
def bookings_detail(booking_id):
    return jsonify(booking_service.get_booking(booking_id).to_dict())


@api.post("/bookings")
def bookings_create():
    booking = booking_service.create_booking(json_body())
    return jsonify(booking.to_dict()), 201


@api.put("/bookings/<int:booking_id>")
def bookings_update(booking_id):
    booking = booking_service.update_booking(booking_id, json_body())
    return jsonify(booking.to_dict())


@api.delete("/bookings/<int:booking_id>")
def bookings_delete(booking_id):
    booking_service.delete_booking(booking_id)
    return jsonify({"message": "Бронирование удалено"})