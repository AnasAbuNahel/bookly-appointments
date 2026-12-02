from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Admin, Service, Staff, WorkingHours


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def next_weekday(weekday: int) -> date:
    d = date.today() + timedelta(days=2)
    while d.weekday() != weekday:
        d += timedelta(days=1)
    return d


@pytest.fixture
def setup(app):
    """Two staff, both working Mon 09:00-12:00; a 60-min service offered by both."""
    a, b = Staff(name="Ana", color="#0d9488"), Staff(name="Ben", color="#7c3aed")
    db.session.add_all([a, b])
    db.session.flush()
    for s in (a, b):
        db.session.add(WorkingHours(staff_id=s.id, weekday=0, start=time(9), end=time(12)))
    svc = Service(name="Massage", duration_min=60, price=Decimal("80.00"), staff=[a, b])
    admin = Admin(email="admin@example.com")
    admin.set_password("Admin-pass-1")
    db.session.add_all([svc, admin])
    db.session.commit()
    return {"a": a, "b": b, "service": svc, "monday": next_weekday(0)}


def iso(day: date, hh: int, mm: int = 0) -> str:
    return datetime.combine(day, time(hh, mm), tzinfo=UTC).isoformat()


def book(client, setup, start, staff=None, **extra):
    body = {
        "service_id": setup["service"].id,
        "start": start,
        "name": "Sara Ali",
        "email": "sara@example.com",
        "phone": "+971 50 123 4567",
        **extra,
    }
    if staff is not None:
        body["staff_id"] = staff.id
    return client.post("/api/bookings", json=body)
