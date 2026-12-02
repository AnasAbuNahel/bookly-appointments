from datetime import UTC, datetime, time, timedelta

from conftest import book, iso

from app.extensions import db
from app.models import WorkingHours


def slots(client, setup, day, staff=None):
    q = f"/api/availability?service_id={setup['service'].id}&date={day.isoformat()}"
    if staff:
        q += f"&staff_id={staff.id}"
    return client.get(q).get_json()["slots"]


def test_slots_fit_inside_working_hours(client, setup):
    s = slots(client, setup, setup["monday"])
    starts = [x["start"][11:16] for x in s]
    assert starts[0] == "09:00" and starts[-1] == "11:00"  # 60-min service must end by 12:00
    assert len(starts) == 9  # every 15 minutes
    assert s[0]["staff_ids"] == sorted([setup["a"].id, setup["b"].id])


def test_day_off_has_no_slots(client, setup):
    assert slots(client, setup, setup["monday"] + timedelta(days=1)) == []


def test_booked_time_removed_for_that_staff_only(client, setup):
    assert book(client, setup, iso(setup["monday"], 10), staff=setup["a"]).status_code == 201
    a_slots = {x["start"][11:16] for x in slots(client, setup, setup["monday"], setup["a"])}
    assert {"09:15", "09:30", "09:45", "10:00", "10:15", "10:30", "10:45"}.isdisjoint(a_slots)
    assert {"09:00", "11:00"} <= a_slots
    shared = {x["start"][11:16]: x["staff_ids"] for x in slots(client, setup, setup["monday"])}
    assert shared["10:00"] == [setup["b"].id]


def test_past_and_lead_time_excluded(client, setup, app):
    now = datetime.now(UTC)
    db.session.add(
        WorkingHours(staff_id=setup["a"].id, weekday=now.weekday(), start=time(0), end=time(23, 45))
    )
    db.session.commit()
    today = slots(client, setup, now.date(), setup["a"])
    earliest = now + timedelta(minutes=app.config["MIN_LEAD_MIN"])
    assert all(datetime.fromisoformat(x["start"]) >= earliest for x in today)


def test_unknown_service_and_bad_date(client, setup):
    assert client.get("/api/availability?service_id=999&date=2030-01-01").status_code == 404
    assert (
        client.get(f"/api/availability?service_id={setup['service'].id}&date=nope").status_code
        == 422
    )
