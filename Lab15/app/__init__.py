import logging

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from app.config import Config
from app.database import db
from app.errors import AppError
from app.models import ROOM_TYPE_LABELS, STATUS_LABELS


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    logging.basicConfig(
        level=app.config.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    db.init_app(app)

    from app.routes.api import api
    from app.routes.web import web

    app.register_blueprint(web)
    app.register_blueprint(api)

    app.json.ensure_ascii = False
    app.jinja_env.globals.update(room_type_labels=ROOM_TYPE_LABELS, status_labels=STATUS_LABELS)

    register_error_handlers(app)
    register_request_logging(app)
    register_cli(app)

    app.logger.info("Приложение отеля запущено")
    return app


def wants_json():
    return request.path.startswith("/api/")


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        app.logger.warning("Ошибка %s: %s", error.status_code, error.message)
        if wants_json():
            return jsonify({"error": error.message}), error.status_code
        if error.status_code == 404:
            return render_template("404.html", message=error.message), 404
        return render_template("error.html", code=error.status_code, message=error.message), error.status_code

    @app.errorhandler(404)
    def handle_404(error):
        if wants_json():
            return jsonify({"error": "Ресурс не найден"}), 404
        return render_template("404.html", message="Страница не найдена"), 404

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        if isinstance(error, HTTPException):
            if wants_json():
                return jsonify({"error": error.description}), error.code
            return error
        app.logger.exception("Необработанная ошибка")
        if wants_json():
            return jsonify({"error": "Внутренняя ошибка сервера"}), 500
        return render_template("error.html", code=500, message="Внутренняя ошибка сервера"), 500


def register_request_logging(app):
    @app.after_request
    def log_response(response):
        app.logger.info("%s %s -> %s", request.method, request.full_path, response.status_code)
        return response


def register_cli(app):
    @app.cli.command("init-db")
    def init_db_command():
        db.create_all()
        app.logger.info("Схема базы данных создана")
        print("Таблицы созданы")

    @app.cli.command("seed-db")
    def seed_db_command():
        from datetime import date, timedelta

        from app.models import Booking, Guest, Room

        if db.session.query(Room).first() is not None:
            print("Данные уже есть")
            return
        rooms = [
            Room(number="101", room_type="standard", capacity=2, floor=1, price_per_night=2500),
            Room(number="102", room_type="standard", capacity=2, floor=1, price_per_night=2600),
            Room(number="201", room_type="comfort", capacity=3, floor=2, price_per_night=4200),
            Room(number="202", room_type="comfort", capacity=2, floor=2, price_per_night=4000),
            Room(number="301", room_type="lux", capacity=4, floor=3, price_per_night=7800),
        ]
        guests = [
            Guest(full_name="Иванов Иван", email="ivanov@example.com", phone="+79001234567"),
            Guest(full_name="Петрова Анна", email="petrova@example.com", phone="+79007654321"),
            Guest(full_name="Сидоров Пётр", email="sidorov@example.com", phone="+79005553535"),
        ]
        db.session.add_all(rooms + guests)
        db.session.flush()
        today = date.today()
        bookings = [
            Booking(
                room=rooms[0],
                guest=guests[0],
                check_in=today + timedelta(days=1),
                check_out=today + timedelta(days=4),
                guests_count=2,
                status="booked",
                total_price=rooms[0].price_per_night * 3,
            ),
            Booking(
                room=rooms[4],
                guest=guests[1],
                check_in=today + timedelta(days=2),
                check_out=today + timedelta(days=5),
                guests_count=3,
                status="booked",
                total_price=rooms[4].price_per_night * 3,
            ),
            Booking(
                room=rooms[2],
                guest=guests[2],
                check_in=today - timedelta(days=5),
                check_out=today - timedelta(days=2),
                guests_count=2,
                status="checked_out",
                total_price=rooms[2].price_per_night * 3,
            ),
        ]
        db.session.add_all(bookings)
        db.session.commit()
        app.logger.info("Демо-данные добавлены")
        print("Демо-данные добавлены")