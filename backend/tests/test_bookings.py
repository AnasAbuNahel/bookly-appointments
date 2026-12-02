from datetime import UTC, datetime, timedelta

from conftest import book, iso

from app.extensions import db
from app.models import Booking, Notification
from app.services.notifications import send_due


def test_create_booking_returns_reference_and_token(client, setup):
    res = book(client, setup, iso(setup["monday"], 9), staff=setup["a"])
    assert res.status_code == 201, res.get_json()
    data = res.get_json()
    assert data["booking"]["reference"].startswith("BK-")
    assert data["booking"]["price"] == "80.00"
    assert "customer_email" not in data["booking"]  # public payload stays minimal
    stored = db.session.scalar(db.select(Booking))
    assert stored.manage_token_hash != data["manage_token"]  # only a hash is stored


def test_double_booking_is_rejected(client, setup):
    assert book(client, setup, iso(setup["monday"], 9), staff=setup["a"]).status_code == 201
    clash = book(client, setup, iso(setup["monday"], 9, 30), staff=setup["a"])
    assert clash.status_code == 409
    assert book(client, setup, iso(setup["monday"], 9, 30), staff=setup["b"]).status_code == 201


def test_any_staff_picks_free_least_busy(client, setup):
    first = book(client, setup, iso(setup["monday"], 9)).get_json()["booking"]["staff"]["id"]
    second = book(client, setup, iso(setup["monday"], 9)).get_json()["booking"]["staff"]["id"]
    assert {first, second} == {setup["a"].id, setup["b"].id}
    assert book(client, setup, iso(setup["monday"], 9)).status_code == 409  # both taken


def test_rejects_off_grid_or_outside_hours(client, setup):
    assert book(client, setup, iso(setup["monday"], 9, 7), staff=setup["a"]).status_code == 409
    assert book(client, setup, iso(setup["monday"], 11, 30), staff=setup["a"]).status_code == 409
    assert book(client, setup, iso(setup["monday"], 18), staff=setup["a"]).status_code == 409


def test_validation(client, setup):
    assert book(client, setup, iso(setup["monday"], 9), email="nope").status_code == 422
    assert book(client, setup, iso(setup["monday"], 9), phone="<script>").status_code == 422
    assert book(client, setup, iso(setup["monday"], 9), name="<b>x</b>").status_code == 422
    assert book(client, setup, "2030-01-01T09:00:00").status_code == 422  # no time zone


def test_manage_and_cancel_with_token(client, setup):
    token = book(client, setup, iso(setup["monday"], 9), staff=setup["a"]).get_json()[
        "manage_token"
    ]
    view = client.get(f"/api/bookings/manage/{token}").get_json()["booking"]
    assert view["can_cancel"] is True
    res = client.post(f"/api/bookings/manage/{token}/cancel")
    assert res.get_json()["booking"]["status"] == "cancelled"
    assert client.post(f"/api/bookings/manage/{token}/cancel").status_code == 409
    # the slot is free again
    assert book(client, setup, iso(setup["monday"], 9), staff=setup["a"]).status_code == 201
    assert client.get("/api/bookings/manage/not-a-real-token").status_code == 404


def test_customer_cannot_cancel_inside_cutoff(client, setup):
    token = book(client, setup, iso(setup["monday"], 9), staff=setup["a"]).get_json()[
        "manage_token"
    ]
    b = db.session.scalar(db.select(Booking))
    b.starts_at = datetime.now(UTC).replace(tzinfo=None) + timedelta(minutes=30)
    db.session.commit()
    assert client.post(f"/api/bookings/manage/{token}/cancel").status_code == 409


def test_emails_are_queued_sent_and_cancelled(client, setup):
    token = book(client, setup, iso(setup["monday"], 9), staff=setup["a"]).get_json()[
        "manage_token"
    ]
    kinds = sorted(n.kind for n in db.session.scalars(db.select(Notification)))
    assert kinds == ["confirmation", "reminder"]
    assert send_due() == 1  # confirmation now, reminder later
    confirmation = db.session.scalar(db.select(Notification).filter_by(kind="confirmation"))
    assert f"/manage/{token}" in confirmation.body
    client.post(f"/api/bookings/manage/{token}/cancel")
    reminder = db.session.scalar(db.select(Notification).filter_by(kind="reminder"))
    assert reminder.cancelled is True
    assert send_due() == 1  # the cancellation email


def test_security_headers(client):
    res = client.get("/api/health")
    assert res.headers["Referrer-Policy"] == "no-referrer"
    assert res.headers["X-Frame-Options"] == "DENY"
