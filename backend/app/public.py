from datetime import date, timedelta

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import select

from .errors import ApiError
from .extensions import db, limiter
from .models import Service, Staff
from .schemas import BookingIn
from .services import bookings as svc
from .services.availability import now_utc, slots_for

bp = Blueprint("public", __name__, url_prefix="/api")


@bp.get("/business")
def business():
    cfg = current_app.config
    return jsonify(
        name=cfg["BUSINESS_NAME"],
        timezone=cfg["BUSINESS_TZ"],
        cancel_cutoff_hours=cfg["CANCEL_CUTOFF_HOURS"],
        max_days_ahead=cfg["MAX_DAYS_AHEAD"],
    )


@bp.get("/services")
def services():
    rows = db.session.scalars(
        select(Service).where(Service.active.is_(True)).order_by(Service.category, Service.name)
    )
    staff = db.session.scalars(select(Staff).where(Staff.active.is_(True)).order_by(Staff.name))
    return jsonify(services=[s.to_dict() for s in rows], staff=[s.to_dict() for s in staff])


@bp.get("/availability")
@limiter.limit("120 per minute")
def availability():
    service = db.session.get(Service, request.args.get("service_id", type=int) or 0)
    if service is None or not service.active:
        raise ApiError("Service not found.", 404)
    try:
        day = date.fromisoformat(request.args.get("date", ""))
    except ValueError as exc:
        raise ApiError("Use date=YYYY-MM-DD.", 422) from exc
    today = now_utc().date()
    if day < today - timedelta(days=1) or day > today + timedelta(
        days=current_app.config["MAX_DAYS_AHEAD"]
    ):
        return jsonify(date=day.isoformat(), slots=[])
    staff_id = request.args.get("staff_id", type=int)
    return jsonify(date=day.isoformat(), slots=slots_for(service, day, staff_id))


@bp.post("/bookings")
@limiter.limit("10 per minute; 50 per day")
def create():
    data = BookingIn.model_validate(request.get_json(silent=True) or {})
    booking, token = svc.create_booking(data)
    return jsonify(booking=booking.to_dict(), manage_token=token), 201


@bp.get("/bookings/manage/<token>")
@limiter.limit("30 per minute")
def manage(token: str):
    booking = svc.by_token(token)
    cutoff = timedelta(hours=current_app.config["CANCEL_CUTOFF_HOURS"])
    data = booking.to_dict()
    data["can_cancel"] = booking.status == "confirmed" and booking.starts_at - now_utc() >= cutoff
    return jsonify(booking=data)


@bp.post("/bookings/manage/<token>/cancel")
@limiter.limit("10 per minute")
def cancel(token: str):
    return jsonify(booking=svc.cancel(svc.by_token(token), by_customer=True).to_dict())
