def test_create_and_list_room(client, admin_headers):
    resp = client.post(
        "/rooms",
        json={"name": "Переговорная A", "capacity": 6, "equipment": ["проектор", "доска"]},
        headers=admin_headers,
    )
    assert resp.status_code == 201
    room = resp.json()
    assert room["name"] == "Переговорная A"
    assert room["capacity"] == 6

    resp = client.get("/rooms")
    assert resp.status_code == 200
    names = [r["name"] for r in resp.json()]
    assert "Переговорная A" in names


def test_room_creation_validation_error(client, admin_headers):
    resp = client.post(
        "/rooms",
        json={"name": "Плохая комната", "capacity": 0, "equipment": []},
        headers=admin_headers,
    )
    assert resp.status_code == 400


def test_get_missing_room_returns_404(client):
    resp = client.get("/rooms/999999")
    assert resp.status_code == 404


def test_non_admin_cannot_create_room(client):
    client.post("/auth/register", json={"username": "student1", "password": "password1"})
    login = client.post("/auth/login", data={"username": "student1", "password": "password1"})
    token = login.json()["access_token"]

    resp = client.post(
        "/rooms",
        json={"name": "Аудитория 101", "capacity": 30, "equipment": []},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
