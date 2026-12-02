from conftest import book, iso


def login(client):
    res = client.post(
        "/api/admin/login", json={"email": "admin@example.com", "password": "Admin-pass-1"}
    )
    assert res.status_code == 200
    return {"X-CSRF-TOKEN": client.get_cookie("csrf_access_token").value}


def test_admin_requires_login(client, setup):
    assert client.get("/api/admin/agenda").status_code == 401
    bad = client.post("/api/admin/login", json={"email": "admin@example.com", "password": "x"})
    assert bad.status_code == 401


def test_agenda_and_stats(client, setup):
    book(client, setup, iso(setup["monday"], 9), staff=setup["a"])
    login(client)
    agenda = client.get(f"/api/admin/agenda?date={setup['monday'].isoformat()}").get_json()
    assert len(agenda["bookings"]) == 1
    assert agenda["bookings"][0]["customer_email"] == "sara@example.com"
    stats = client.get("/api/admin/stats").get_json()
    assert stats["upcoming"] == 1
    assert stats["popular"][0]["name"] == "Massage"


def test_admin_cancel_needs_csrf(client, setup):
    book(client, setup, iso(setup["monday"], 9), staff=setup["a"])
    headers = login(client)
    assert client.post("/api/admin/bookings/1/cancel").status_code == 401
    res = client.post("/api/admin/bookings/1/cancel", headers=headers)
    assert res.get_json()["booking"]["status"] == "cancelled"


def test_update_service(client, setup):
    headers = login(client)
    res = client.patch(
        f"/api/admin/services/{setup['service'].id}",
        json={"price": 95, "active": False},
        headers=headers,
    )
    assert res.get_json()["service"]["price"] == "95.00"
    assert client.get("/api/services").get_json()["services"] == []
    bad = client.patch(
        f"/api/admin/services/{setup['service'].id}", json={"duration_min": 1}, headers=headers
    )
    assert bad.status_code == 422
