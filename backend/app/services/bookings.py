from __future__ import annotations

from datetime import UTC, datetime, timedelta

from flask import current_app
from sqlalchemy import select

from ..errors import ApiError
from ..extensions import db
from ..models import Booking, Service, Staff, hash_token
from .availability import busy_intervals, is_free, now_utc, slots_for, tz
from .notifications import queue_cancellation, queue_for_new_booking


def parse_start(value: str) -> datetime:
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ApiError("Invalid start time.", 422) from exc
    if dt.tzinfo is None:
        raise ApiError("Start time must include a time zone.", 422)
    return dt.astimezone(UTC).replace(tzinfo=None)


def _lock_staff(staff_id: int) -> Staff:
    # Row lock serialises concurrent bookings for the same person (PostgreSQL); the overlap
    # check below then runs without races, so two customers can't grab the same slot.
    staff = db.session.execute(
        select(Staff).where(Staff.id == staff_id, Staff.active.is_(True)).with_for_update()
    ).scalar_one_or_none()
    if staff is None:
        raise ApiError("Staff member not available.", 404)
    return staff


def _validate_slot(service: Service, staff_id: int, start: datetime) -> None:
    local_day = start.replace(tzinfo=UTC).astimezone(tz()).date()
    if (local_day - now_utc().date()).days > current_app.config["MAX_DAYS_AHEAD"]:
        raise ApiError("That date is too far ahead.", 422)
    valid = {
        s["start"] for s in slots_for(service, local_day, staff_id) if staff_id in s["staff_ids"]
    }
    if start.replace(tzinfo=UTC).isoformat() not in valid:
        raise ApiError("Sorry, that time is no longer available. Please pick another slot.", 409)


def pick_staff(service: Service, start: datetime) -> int:
    """'Any professional': choose the least busy free person that day (fair distribution)."""
    end = start + timedelta(minutes=service.duration_min)
    day = start.replace(tzinfo=UTC).astimezone(tz()).date()
    candidates = [
        s
        for s in service.staff
        if s.active
        and any(
            start.replace(tzinfo=UTC).isoformat() == x["start"] and s.id in x["staff_ids"]
            for x in slots_for(service, day, s.id)
        )
    ]
    if not candidates:
        raise ApiError("Sorry, that time is no longer available. Please pick another slot.", 409)
    load = busy_intervals(
        [s.id for s in candidates], start - timedelta(hours=24), end + timedelta(hours=24)
    )
    return min(candidates, key=lambda s: (len(load[s.id]), s.id)).id


def create_booking(data) -> tuple[Booking, str]:
    service = db.session.get(Service, data.service_id)
    if service is None or not service.active:
        raise ApiError("Service not found.", 404)
    start = parse_start(data.start)
    staff_id = data.staff_id or pick_staff(service, start)
    if staff_id not in {s.id for s in service.staff}:
        raise ApiError("This professional does not offer that service.", 422)

    staff = _lock_staff(staff_id)
    _validate_slot(service, staff_id, start)
    end = start + timedelta(minutes=service.duration_min)
    if not is_free(staff, start, end):
        raise ApiError("Sorry, that time is no longer available. Please pick another slot.", 409)

    token, token_hash = Booking.new_token()
    booking = Booking(
        reference=Booking.new_reference(),
        service=service,
        staff=staff,
        starts_at=start,
        ends_at=end,
        customer_name=data.name.strip(),
        customer_email=data.email.lower(),
        customer_phone=data.phone.strip(),
        notes=data.notes.strip(),
        price=service.price,
        manage_token_hash=token_hash,
    )
    db.session.add(booking)
    db.session.flush()
    queue_for_new_booking(booking, token)
    db.session.commit()
    return booking, token


def by_token(token: str) -> Booking:
    booking = db.session.scalar(
        select(Booking).where(Booking.manage_token_hash == hash_token(token))
    )
    if booking is None:
        raise ApiError("Booking not found.", 404)
    return booking


def cancel(booking: Booking, by_customer: bool) -> Booking:
    if booking.status == "cancelled":
        raise ApiError("This booking is already cancelled.", 409)
    cutoff = timedelta(hours=current_app.config["CANCEL_CUTOFF_HOURS"])
    if by_customer and booking.starts_at - now_utc() < cutoff:
        raise ApiError(
            f"Online cancellation closes {current_app.config['CANCEL_CUTOFF_HOURS']} hours before "
            "the appointment. Please call us.",
            409,
        )
    booking.status = "cancelled"
    queue_cancellation(booking)
    db.session.commit()
    return booking
