def create_room(client, admin_headers, name="Переговорная B", capacity=4):
    resp = client.post(
        "/rooms",
        json={"name": name, "capacity": capacity, "equipment": ["конференц-связь"]},
        headers=admin_headers,
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_booking_creation_success(client, admin_headers):
    room_id = create_room(client, admin_headers, name="Переговорная C")
    resp = client.post(
        "/bookings",
        json={
            "room_id": room_id,
            "start_time": "2026-08-01T10:00:00",
            "end_time": "2026-08-01T11:00:00",
            "username": "ivanov",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "active"


def test_booking_conflict_returns_409(client, admin_headers):
    room_id = create_room(client, admin_headers, name="Переговорная D")

    resp1 = client.post(
        "/bookings",
        json={
            "room_id": room_id,
            "start_time": "2026-08-02T10:00:00",
            "end_time": "2026-08-02T12:00:00",
            "username": "petrov",
        },
    )
    assert resp1.status_code == 201

    resp2 = client.post(
        "/bookings",
        json={
            "room_id": room_id,
            "start_time": "2026-08-02T11:00:00",
            "end_time": "2026-08-02T13:00:00",
            "username": "sidorov",
        },
    )
    assert resp2.status_code == 409


def test_booking_after_cancellation_is_allowed(client, admin_headers):
    room_id = create_room(client, admin_headers, name="Переговорная E")

    resp1 = client.post(
        "/bookings",
        json={
            "room_id": room_id,
            "start_time": "2026-08-03T09:00:00",
            "end_time": "2026-08-03T10:00:00",
            "username": "ivanov",
        },
    )
    booking_id = resp1.json()["id"]

    cancel_resp = client.delete(f"/bookings/{booking_id}")
    assert cancel_resp.status_code == 200

    resp2 = client.post(
        "/bookings",
        json={
            "room_id": room_id,
            "start_time": "2026-08-03T09:00:00",
            "end_time": "2026-08-03T10:00:00",
            "username": "sidorov",
        },
    )
    assert resp2.status_code == 201


def test_booking_invalid_time_range_returns_400(client, admin_headers):
    room_id = create_room(client, admin_headers, name="Переговорная F")
    resp = client.post(
        "/bookings",
        json={
            "room_id": room_id,
            "start_time": "2026-08-04T12:00:00",
            "end_time": "2026-08-04T10:00:00",
            "username": "ivanov",
        },
    )
    assert resp.status_code == 400


def test_available_rooms_excludes_booked(client, admin_headers):
    room_id = create_room(client, admin_headers, name="Переговорная G", capacity=8)
    client.post(
        "/bookings",
        json={
            "room_id": room_id,
            "start_time": "2026-08-05T10:00:00",
            "end_time": "2026-08-05T11:00:00",
            "username": "ivanov",
        },
    )

    resp = client.get(
        "/rooms/available",
        params={"start": "2026-08-05T10:30:00", "end": "2026-08-05T10:45:00", "capacity": 8},
    )
    assert resp.status_code == 200
    ids = [r["id"] for r in resp.json()]
    assert room_id not in ids

    resp2 = client.get(
        "/rooms/available",
        params={"start": "2026-08-05T12:00:00", "end": "2026-08-05T13:00:00", "capacity": 8},
    )
    ids2 = [r["id"] for r in resp2.json()]
    assert room_id in ids2
