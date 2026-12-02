import os
import threading

import pytest
from conftest import iso

from app.extensions import db

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL", "").startswith("postgresql"),
    reason="Row-level locking needs PostgreSQL (set TEST_DATABASE_URL); runs in CI.",
)


def test_same_slot_booked_concurrently_only_once(app, setup):
    db.session.commit()
    body = {
        "service_id": setup["service"].id,
        "staff_id": setup["a"].id,
        "start": iso(setup["monday"], 9),
        "name": "Racer",
        "email": "r@example.com",
        "phone": "+971501234567",
    }
    results, barrier = [], threading.Barrier(4)

    def attempt():
        client = app.test_client()
        barrier.wait()
        results.append(client.post("/api/bookings", json=body).status_code)

    threads = [threading.Thread(target=attempt) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [201, 409, 409, 409]
