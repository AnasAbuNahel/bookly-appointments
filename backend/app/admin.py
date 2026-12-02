from datetime import UTC, date, datetime, timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    unset_jwt_cookies,
)
from sqlalchemy import func, select

from .errors import ApiError
from .extensions import db, limiter
from .models import Admin, Booking, Service
from .schemas import LoginIn, ServiceUpdateIn
from .services import bookings as svc
from .services.availability import now_utc, to_utc_naive, tz

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data = LoginIn.model_validate(request.get_json(silent=True) or {})
    admin = db.session.scalar(select(Admin).where(Admin.email == data.email.lower()))
    if admin is None or not admin.check_password(data.password):
        raise ApiError("Invalid email or password.", 401)
    response = jsonify(email=admin.email)
    set_access_cookies(response, create_access_token(identity=str(admin.id)))
    return response


@bp.post("/logout")
def logout():
    response = jsonify(ok=True)
    unset_jwt_cookies(response)
    return response


@bp.get("/me")
@jwt_required()
def me():
    admin = db.session.get(Admin, int(get_jwt_identity()))
    if admin is None:
        raise ApiError("Please sign in.", 401)
    return jsonify(email=admin.email)


def _local_day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, datetime.min.time(), tzinfo=tz())
    return to_utc_naive(start), to_utc_naive(start + timedelta(days=1))


@bp.get("/agenda")
@jwt_required()
def agenda():
    try:
        day = date.fromisoformat(
            request.args.get("date")
            or now_utc().replace(tzinfo=UTC).astimezone(tz()).date().isoformat()
        )
    except ValueError as exc:
        raise ApiError("Use date=YYYY-MM-DD.", 422) from exc
    start, end = _local_day_bounds(day)
    rows = db.session.scalars(
        select(Booking)
        .where(Booking.starts_at >= start, Booking.starts_at < end)
        .order_by(Booking.starts_at)
    )
    return jsonify(date=day.isoformat(), bookings=[b.to_dict(private=True) for b in rows])


@bp.get("/stats")
@jwt_required()
def stats():
    today = now_utc().replace(tzinfo=UTC).astimezone(tz()).date()
    t0, t1 = _local_day_bounds(today)
    w0 = _local_day_bounds(today - timedelta(days=today.weekday()))[0]
    w1 = w0 + timedelta(days=7)
    confirmed = Booking.status == "confirmed"

    def count(*conds):
        return db.session.scalar(select(func.count(Booking.id)).where(*conds)) or 0

    revenue = db.session.scalar(
        select(func.coalesce(func.sum(Booking.price), 0)).where(
            confirmed, Booking.starts_at >= w0, Booking.starts_at < w1
        )
    )
    upcoming = count(confirmed, Booking.starts_at >= now_utc())
    total_week = count(Booking.starts_at >= w0, Booking.starts_at < w1)
    cancelled_week = count(
        Booking.status == "cancelled", Booking.starts_at >= w0, Booking.starts_at < w1
    )
    popular = db.session.execute(
        select(Service.name, func.count(Booking.id).label("n"))
        .join(Booking, Booking.service_id == Service.id)
        .where(confirmed, Booking.starts_at >= w0 - timedelta(days=21))
        .group_by(Service.name)
        .order_by(func.count(Booking.id).desc())
        .limit(5)
    ).all()
    return jsonify(
        today=count(confirmed, Booking.starts_at >= t0, Booking.starts_at < t1),
        upcoming=upcoming,
        week_revenue=f"{revenue:.2f}",
        cancellation_rate=round(100 * cancelled_week / total_week, 1) if total_week else 0,
        popular=[{"name": n, "count": c} for n, c in popular],
    )


@bp.post("/bookings/<int:booking_id>/cancel")
@jwt_required()
def cancel(booking_id: int):
    booking = db.session.get(Booking, booking_id)
    if booking is None:
        raise ApiError("Booking not found.", 404)
    return jsonify(booking=svc.cancel(booking, by_customer=False).to_dict(private=True))


@bp.patch("/services/<int:service_id>")
@jwt_required()
def update_service(service_id: int):
    service = db.session.get(Service, service_id)
    if service is None:
        raise ApiError("Service not found.", 404)
    data = ServiceUpdateIn.model_validate(request.get_json(silent=True) or {})
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(service, field, value)
    db.session.commit()
    return jsonify(service=service.to_dict())
