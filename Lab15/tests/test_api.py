def create_room(client, number="101", **extra):
    payload = {
        "number": number,
        "room_type": "standard",
        "capacity": 2,
        "floor": 1,
        "price_per_night": 2500,
        "is_active": True,
    }
    payload.update(extra)
    return client.post("/api/rooms", json=payload)


def create_guest(client, email="ivanov@example.com"):
    return client.post(
        "/api/guests",
        json={"full_name": "Иванов Иван", "email": email, "phone": "+79001234567"},
    )


def test_room_crud(client):
    response = create_room(client)
    assert response.status_code == 201
    room_id = response.get_json()["id"]
    assert client.get(f"/api/rooms/{room_id}").status_code == 200
    response = client.put(f"/api/rooms/{room_id}", json={"price_per_night": 3000})
    assert response.status_code == 200
    assert response.get_json()["price_per_night"] == 3000
    assert client.get("/api/rooms").get_json()[0]["number"] == "101"
    assert client.delete(f"/api/rooms/{room_id}").status_code == 200
    assert client.get(f"/api/rooms/{room_id}").status_code == 404


def test_duplicate_room_conflict(client):
    assert create_room(client).status_code == 201
    assert create_room(client).status_code == 409


def test_invalid_room(client):
    assert create_room(client, price_per_night=-5).status_code == 400
    assert create_room(client, number="").status_code == 400
    assert create_room(client, capacity="abc").status_code == 400


def test_room_search_filter_sort(client):
    create_room(client, "101", room_type="standard", price_per_night=2500)
    create_room(client, "301", room_type="lux", price_per_night=7800, capacity=4)
    data = client.get("/api/rooms?room_type=lux").get_json()
    assert len(data) == 1 and data[0]["number"] == "301"
    assert len(client.get("/api/rooms?search=10").get_json()) == 1
    assert client.get("/api/rooms?sort=price_desc").get_json()[0]["number"] == "301"
    assert len(client.get("/api/rooms?capacity=3").get_json()) == 1


def test_booking_flow_and_conflicts(client):
    room_id = create_room(client).get_json()["id"]
    guest_id = create_guest(client).get_json()["id"]
    payload = {
        "room_id": room_id,
        "guest_id": guest_id,
        "check_in": "2026-12-01",
        "check_out": "2026-12-04",
        "guests_count": 2,
    }
    booking = client.post("/api/bookings", json=payload)
    assert booking.status_code == 201
    assert booking.get_json()["total_price"] == 7500
    assert client.post("/api/bookings", json=payload).status_code == 409
    assert client.post("/api/bookings", json=dict(payload, check_out="2026-11-30")).status_code == 400
    assert client.post("/api/bookings", json=dict(payload, guests_count=5)).status_code == 400
    assert client.delete(f"/api/rooms/{room_id}").status_code == 409
    assert client.delete(f"/api/guests/{guest_id}").status_code == 409
    booking_id = booking.get_json()["id"]
    response = client.put(f"/api/bookings/{booking_id}", json={"status": "cancelled"})
    assert response.status_code == 200
    assert client.post("/api/bookings", json=payload).status_code == 201
    assert client.delete(f"/api/bookings/{booking_id}").status_code == 200


def test_booking_update_overlap(client):
    room_id = create_room(client).get_json()["id"]
    guest_id = create_guest(client).get_json()["id"]
    first = client.post(
        "/api/bookings",
        json={"room_id": room_id, "guest_id": guest_id, "check_in": "2026-12-01", "check_out": "2026-12-03"},
    ).get_json()
    second = client.post(
        "/api/bookings",
        json={"room_id": room_id, "guest_id": guest_id, "check_in": "2026-12-05", "check_out": "2026-12-07"},
    ).get_json()
    response = client.put(
        f"/api/bookings/{second['id']}", json={"check_in": "2026-12-02", "check_out": "2026-12-04"}
    )
    assert response.status_code == 409
    response = client.put(
        f"/api/bookings/{first['id']}", json={"check_in": "2026-12-01", "check_out": "2026-12-04"}
    )
    assert response.status_code == 200


def test_not_found(client):
    assert client.get("/api/rooms/999").status_code == 404
    assert client.get("/api/guests/999").status_code == 404
    assert client.get("/api/bookings/999").status_code == 404
    assert client.get("/no-such-page").status_code == 404
    assert client.get("/api/no-such-resource").status_code == 404


def test_web_pages(client):
    create_room(client)
    create_guest(client)
    assert client.get("/").status_code == 200
    assert client.get("/rooms").status_code == 200
    assert client.get("/guests").status_code == 200
    assert client.get("/bookings").status_code == 200
    assert client.get("/rooms/create").status_code == 200
    assert client.get("/guests/create").status_code == 200
    assert client.get("/bookings/create").status_code == 200


def test_web_create_room_form(client):
    response = client.post(
        "/rooms/create",
        data={
            "number": "201",
            "room_type": "comfort",
            "capacity": "3",
            "floor": "2",
            "price_per_night": "4200",
            "is_active": "on",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "201" in response.get_data(as_text=True)