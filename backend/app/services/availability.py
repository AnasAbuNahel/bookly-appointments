"""Slot generation: working hours − existing bookings − lead time, in the business time zone."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import current_app
from sqlalchemy import select

from ..extensions import db
from ..models import Booking, Service, Staff, WorkingHours


def tz() -> ZoneInfo:
    return ZoneInfo(current_app.config["BUSINESS_TZ"])


def to_utc_naive(local: datetime) -> datetime:
    return local.astimezone(UTC).replace(tzinfo=None)


def now_utc() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def overlaps(a_start, a_end, b_start, b_end) -> bool:
    return a_start < b_end and b_start < a_end


def busy_intervals(staff_ids: list[int], day_start: datetime, day_end: datetime) -> dict[int, list]:
    rows = db.session.execute(
        select(Booking.staff_id, Booking.starts_at, Booking.ends_at).where(
            Booking.staff_id.in_(staff_ids),
            Booking.status == "confirmed",
            Booking.starts_at < day_end,
            Booking.ends_at > day_start,
        )
    )
    busy: dict[int, list] = defaultdict(list)
    for staff_id, start, end in rows:
        busy[staff_id].append((start, end))
    return busy


def slots_for(service: Service, day: date, staff_id: int | None = None) -> list[dict]:
    """Returns bookable start times (UTC ISO) with the staff who can take each one."""
    cfg = current_app.config
    staff = [s for s in service.staff if s.active and (staff_id is None or s.id == staff_id)]
    if not staff:
        return []
    zone = tz()
    duration = timedelta(minutes=service.duration_min)
    step = timedelta(minutes=cfg["SLOT_STEP_MIN"])
    earliest = now_utc() + timedelta(minutes=cfg["MIN_LEAD_MIN"])

    local_midnight = datetime.combine(day, datetime.min.time(), tzinfo=zone)
    day_start, day_end = (
        to_utc_naive(local_midnight),
        to_utc_naive(local_midnight + timedelta(days=1)),
    )
    busy = busy_intervals([s.id for s in staff], day_start, day_end)
    hours = db.session.scalars(
        select(WorkingHours).where(
            WorkingHours.staff_id.in_([s.id for s in staff]), WorkingHours.weekday == day.weekday()
        )
    ).all()

    found: dict[datetime, list[int]] = defaultdict(list)
    for window in hours:
        cursor = datetime.combine(day, window.start, tzinfo=zone)
        close = datetime.combine(day, window.end, tzinfo=zone)
        while cursor + duration <= close:
            start, end = to_utc_naive(cursor), to_utc_naive(cursor + duration)
            if start >= earliest and not any(
                overlaps(start, end, b0, b1) for b0, b1 in busy[window.staff_id]
            ):
                found[start].append(window.staff_id)
            cursor += step
    return [
        {"start": t.replace(tzinfo=UTC).isoformat(), "staff_ids": sorted(set(ids))}
        for t, ids in sorted(found.items())
    ]


def is_free(
    staff: Staff, start: datetime, end: datetime, ignore_booking: int | None = None
) -> bool:
    q = select(Booking.id).where(
        Booking.staff_id == staff.id,
        Booking.status == "confirmed",
        Booking.starts_at < end,
        Booking.ends_at > start,
    )
    if ignore_booking:
        q = q.where(Booking.id != ignore_booking)
    return db.session.execute(q.limit(1)).first() is None
