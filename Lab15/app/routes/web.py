from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.errors import AppError
from app.models import BOOKING_STATUSES, ROOM_TYPES
from app.services import BookingService, GuestService, RoomService

web = Blueprint("web", __name__)

room_service = RoomService()
guest_service = GuestService()
booking_service = BookingService()


@web.route("/")
def index():
    return render_template(
        "index.html",
        rooms_count=room_service.count(),
        guests_count=guest_service.count(),
        bookings_count=booking_service.count(),
        recent_bookings=booking_service.list_bookings({"sort": "check_in_desc"})[:5],
    )


@web.route("/rooms")
def rooms_list():
    rooms = room_service.list_rooms(request.args)
    return render_template("rooms/list.html", rooms=rooms, room_types=ROOM_TYPES, args=request.args)


@web.route("/rooms/create", methods=["GET", "POST"])
def rooms_create():
    if request.method == "POST":
        data = request.form.to_dict()
        data["is_active"] = "is_active" in request.form
        try:
            room = room_service.create_room(data)
        except AppError as error:
            flash(error.message, "error")
            return render_template("rooms/create.html", room_types=ROOM_TYPES, form=data), error.status_code
        flash("Номер создан", "success")
        return redirect(url_for("web.rooms_detail", room_id=room.id))
    return render_template("rooms/create.html", room_types=ROOM_TYPES, form={})


@web.route("/rooms/<int:room_id>")
def rooms_detail(room_id):
    room = room_service.get_room(room_id)
    return render_template("rooms/detail.html", room=room)


@web.route("/rooms/<int:room_id>/edit", methods=["GET", "POST"])
def rooms_edit(room_id):
    room = room_service.get_room(room_id)
    if request.method == "POST":
        data = request.form.to_dict()
        data["is_active"] = "is_active" in request.form
        try:
            room_service.update_room(room_id, data)
        except AppError as error:
            flash(error.message, "error")
            return render_template("rooms/edit.html", room=room, room_types=ROOM_TYPES, form=data), error.status_code
        flash("Номер обновлён", "success")
        return redirect(url_for("web.rooms_detail", room_id=room_id))
    return render_template("rooms/edit.html", room=room, room_types=ROOM_TYPES, form=room.to_dict())


@web.route("/rooms/<int:room_id>/delete", methods=["POST"])
def rooms_delete(room_id):
    try:
        room_service.delete_room(room_id)
    except AppError as error:
        flash(error.message, "error")
        return redirect(url_for("web.rooms_detail", room_id=room_id))
    flash("Номер удалён", "success")
    return redirect(url_for("web.rooms_list"))


@web.route("/guests")
def guests_list():
    guests = guest_service.list_guests(request.args)
    return render_template("guests/list.html", guests=guests, args=request.args)


@web.route("/guests/create", methods=["GET", "POST"])
def guests_create():
    if request.method == "POST":
        data = request.form.to_dict()
        try:
            guest = guest_service.create_guest(data)
        except AppError as error:
            flash(error.message, "error")
            return render_template("guests/create.html", form=data), error.status_code
        flash("Гость добавлен", "success")
        return redirect(url_for("web.guests_detail", guest_id=guest.id))
    return render_template("guests/create.html", form={})


@web.route("/guests/<int:guest_id>")
def guests_detail(guest_id):
    guest = guest_service.get_guest(guest_id)
    return render_template("guests/detail.html", guest=guest)


@web.route("/guests/<int:guest_id>/edit", methods=["GET", "POST"])
def guests_edit(guest_id):
    guest = guest_service.get_guest(guest_id)
    if request.method == "POST":
        data = request.form.to_dict()
        try:
            guest_service.update_guest(guest_id, data)
        except AppError as error:
            flash(error.message, "error")
            return render_template("guests/edit.html", guest=guest, form=data), error.status_code
        flash("Данные гостя обновлены", "success")
        return redirect(url_for("web.guests_detail", guest_id=guest_id))
    return render_template("guests/edit.html", guest=guest, form=guest.to_dict())


@web.route("/guests/<int:guest_id>/delete", methods=["POST"])
def guests_delete(guest_id):
    try:
        guest_service.delete_guest(guest_id)
    except AppError as error:
        flash(error.message, "error")
        return redirect(url_for("web.guests_detail", guest_id=guest_id))
    flash("Гость удалён", "success")
    return redirect(url_for("web.guests_list"))


@web.route("/bookings")
def bookings_list():
    bookings = booking_service.list_bookings(request.args)
    return render_template(
        "bookings/list.html",
        bookings=bookings,
        statuses=BOOKING_STATUSES,
        rooms=room_service.list_rooms({}),
        args=request.args,
    )


@web.route("/bookings/create", methods=["GET", "POST"])
def bookings_create():
    rooms = room_service.list_rooms({})
    guests = guest_service.list_guests({})
    if request.method == "POST":
        data = request.form.to_dict()
        try:
            booking = booking_service.create_booking(data)
        except AppError as error:
            flash(error.message, "error")
            return render_template(
                "bookings/create.html", rooms=rooms, guests=guests, statuses=BOOKING_STATUSES, form=data
            ), error.status_code
        flash("Бронирование создано", "success")
        return redirect(url_for("web.bookings_detail", booking_id=booking.id))
    return render_template(
        "bookings/create.html", rooms=rooms, guests=guests, statuses=BOOKING_STATUSES, form=request.args
    )


@web.route("/bookings/<int:booking_id>")
def bookings_detail(booking_id):
    booking = booking_service.get_booking(booking_id)
    return render_template("bookings/detail.html", booking=booking)


@web.route("/bookings/<int:booking_id>/edit", methods=["GET", "POST"])
def bookings_edit(booking_id):
    booking = booking_service.get_booking(booking_id)
    if request.method == "POST":
        data = request.form.to_dict()
        try:
            booking_service.update_booking(booking_id, data)
        except AppError as error:
            flash(error.message, "error")
            return render_template(
                "bookings/edit.html", booking=booking, statuses=BOOKING_STATUSES, form=data
            ), error.status_code
        flash("Бронирование обновлено", "success")
        return redirect(url_for("web.bookings_detail", booking_id=booking_id))
    return render_template(
        "bookings/edit.html", booking=booking, statuses=BOOKING_STATUSES, form=booking.to_dict()
    )


@web.route("/bookings/<int:booking_id>/delete", methods=["POST"])
def bookings_delete(booking_id):
    try:
        booking_service.delete_booking(booking_id)
    except AppError as error:
        flash(error.message, "error")
        return redirect(url_for("web.bookings_detail", booking_id=booking_id))
    flash("Бронирование удалено", "success")
    return redirect(url_for("web.bookings_list"))